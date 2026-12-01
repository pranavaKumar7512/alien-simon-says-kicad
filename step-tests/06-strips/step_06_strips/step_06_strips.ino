// Step 06 (strips) bench test: the four 6-pixel WS2812B strips, lit one at a time.
//
// WHAT IT TESTS: each strip is lit in turn, red, green, blue, yellow, on the pin the game
// firmware uses for it (D2, D12, D4, D3), at LOW brightness. The sequence order and the
// D13 blink per strip show that the sketch drives the four data pins in order. The
// sketch cannot see the pixels: the colours and the wiring to each strip are judged
// with a screenshot or on the bench (see README.md).
//
// PINS (from the game firmware): RED D2, GREEN D12, BLUE D4, YELLOW D3 (6 pixels each).
// The LCD (step 05) shows the phase as a display only; a missing LCD does not change
// the verdict.
//
// HOW TO READ THE RESULT
//   Serial Monitor, 9600 baud: READY once, then "STATE strips wait" for 1 s, then for
//   each strip in turn "STATE strip <name> lit" and "STATE strip <name> dark" (one
//   cycle is 1 s: lit 0.6 s, dark 0.4 s). After the four strips the line repeats
//   "PASS strips R=1 G=1 B=1 Y=1".
//   D13 (on-board LED), for a bench without the Serial Monitor: on while a strip is lit
//   (one pulse per strip, four in total), then fast blink (100 ms on/off) = PASS.
//
// SAFETY (see README.md in this folder):
//   - Strips need the external 5 V supply. Never run them from USB. USB and the 5 V
//     supply must NEVER be connected at once.
//   - Brightness is LOW on purpose (TEST_BRIGHTNESS, 24 of 255). The game firmware uses 255.
//   - Startup: D5 and A2 are driven LOW (motor driver inputs), the four strips are
//     cleared, the servo is NOT attached. D9 and D10 are never used (Timer1 belongs to
//     the servo): no analogWrite, no Servo library.
#include <stdio.h>
#include <Wire.h>
#include <Adafruit_NeoPixel.h>

static const uint8_t STRIP_COUNT = 4;
static const uint8_t STRIP_PINS[STRIP_COUNT] = {2, 12, 4, 3};  // red, green, blue, yellow
static const char *const STRIP_NAMES[STRIP_COUNT] = {"red", "green", "blue", "yellow"};
static const char *const STRIP_LCD[STRIP_COUNT] = {"RED", "GREEN", "BLUE", "YELLOW"};
// Colours as in the game firmware (player_led_feedback.h), red/green/blue/yellow.
static const uint8_t STRIP_RGB[STRIP_COUNT][3] = {
    {255, 0, 0}, {0, 255, 0}, {0, 0, 255}, {255, 140, 0}};
static const uint8_t STRIP_PIXELS = 6;
static const uint8_t TEST_BRIGHTNESS = 24;  // of 255: LOW on purpose (the game uses 255)
static const uint32_t HOLD_MS = 1000;       // dark before the first strip
static const uint32_t PHASE_MS = 1000;      // one strip: lit then dark
static const uint32_t LIT_MS = 600;         // lit part of each phase
static const uint32_t TICK_MS = 250;        // serial line repeat period
static const uint8_t NO_PHASE = 255;
static const uint8_t MOTOR_M1A_PIN = 5;
static const uint8_t MOTOR_M1B_PIN = A2;
static const uint8_t STATUS_LED_PIN = 13;
static const uint8_t LCD_ADDRESS = 0x3E;
static const uint8_t LCD_COLUMNS = 16;

static uint32_t startMs = 0;
static uint32_t lastTick = 0;
static uint8_t shownPhase = NO_PHASE;
static bool shownLit = false;
static uint16_t lcdNack = 0;

static void quietOutputs() {
  // Motor driver inputs have no pull-downs: hold them LOW before anything else.
  pinMode(MOTOR_M1A_PIN, OUTPUT);
  digitalWrite(MOTOR_M1A_PIN, LOW);
  pinMode(MOTOR_M1B_PIN, OUTPUT);
  digitalWrite(MOTOR_M1B_PIN, LOW);
  // Clear the strips if any are wired (a later bench may have them).
  for (uint8_t s = 0; s < STRIP_COUNT; ++s) {
    Adafruit_NeoPixel strip(STRIP_PIXELS, STRIP_PINS[s], NEO_GRB + NEO_KHZ800);
    strip.begin();
    strip.clear();
    strip.show();
  }
}

// Lights (lit = true) or clears one whole strip. A fresh object per call: the data pin
// is set in the constructor, and the LEDs keep their last colour after the object ends.
static void setStrip(uint8_t index, bool lit) {
  Adafruit_NeoPixel strip(STRIP_PIXELS, STRIP_PINS[index], NEO_GRB + NEO_KHZ800);
  strip.begin();
  strip.setBrightness(TEST_BRIGHTNESS);
  strip.clear();
  if (lit) {
    for (uint8_t p = 0; p < STRIP_PIXELS; ++p) {
      strip.setPixelColor(p, STRIP_RGB[index][0], STRIP_RGB[index][1], STRIP_RGB[index][2]);
    }
  }
  strip.show();
}

// One I2C transaction to the LCD. A NACK (no LCD on this bench) is counted, never retried.
static bool lcdTransfer(uint8_t control, const uint8_t *data, uint8_t length) {
  Wire.beginTransmission(LCD_ADDRESS);
  Wire.write(control);
  for (uint8_t i = 0; i < length; ++i) Wire.write(data[i]);
  const bool ok = Wire.endTransmission() == 0;
  if (!ok) ++lcdNack;
  return ok;
}

static bool lcdCommand(uint8_t command) {
  return lcdTransfer(0x80, &command, 1);  // Seeed Grove library: command control byte
}

// Writes 16 characters (space padded) to row 0 (DDRAM 0x80) or row 1 (DDRAM 0xC0).
static bool lcdRow(uint8_t row, const char *text) {
  uint8_t cells[LCD_COLUMNS];
  uint8_t i = 0;
  for (; i < LCD_COLUMNS && text[i] != '\0'; ++i) cells[i] = (uint8_t)text[i];
  for (; i < LCD_COLUMNS; ++i) cells[i] = ' ';
  if (!lcdCommand(row == 0 ? 0x80 : 0xC0)) return false;
  return lcdTransfer(0x40, cells, LCD_COLUMNS);  // Seeed Grove library: data control byte
}

// Same command sequence and waits as the step 05 test (Seeed Grove library style).
static void lcdInit() {
  delay(50);
  lcdCommand(0x28);  // 4-bit, two-line, 5x8 font
  delay(5);
  lcdCommand(0x28);
  delay(1);
  lcdCommand(0x28);
  delay(1);
  lcdCommand(0x28);
  delay(1);
  lcdCommand(0x0C);  // display on, cursor/blink off
  delay(2);
  lcdCommand(0x01);  // clear display
  delay(2);
  lcdCommand(0x06);  // left-to-right entry mode
}

void setup() {
  quietOutputs();
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.begin(9600);
  Serial.println(F("READY step_06_strips"));

  Wire.begin();
  Wire.setWireTimeout(25000UL, true);  // bound a stalled bus instead of hanging
  lcdInit();
  lcdRow(0, "STEP 06 STRIPS");
  lcdRow(1, "WAIT");

  startMs = millis();
  lastTick = startMs;
}

void loop() {
  const uint32_t now = millis();
  const uint32_t t = now - startMs;

  // Work out the phase: NO_PHASE while holding, 0..3 for a strip, STRIP_COUNT when done.
  uint8_t phase = NO_PHASE;
  bool lit = false;
  if (t >= HOLD_MS) {
    const uint32_t u = t - HOLD_MS;
    const uint32_t index = u / PHASE_MS;
    if (index < STRIP_COUNT) {
      phase = (uint8_t)index;
      lit = (u % PHASE_MS) < LIT_MS;
    } else {
      phase = STRIP_COUNT;
    }
  }

  // Change the strips only when the phase or the lit state changes.
  if (phase != shownPhase || lit != shownLit) {
    if (shownPhase < STRIP_COUNT && shownLit) setStrip(shownPhase, false);
    if (phase < STRIP_COUNT && lit) setStrip(phase, true);
    if (phase != shownPhase) {
      if (phase < STRIP_COUNT) {
        lcdRow(1, STRIP_LCD[phase]);
      } else if (phase == STRIP_COUNT) {
        lcdRow(1, "PASS 4 STRIPS");
      }
    }
    shownPhase = phase;
    shownLit = lit;
  }

  // D13: on while a strip is lit; fast blink once all four were shown.
  if (phase == STRIP_COUNT) {
    digitalWrite(STATUS_LED_PIN, ((now / 100) % 2) ? HIGH : LOW);
  } else {
    digitalWrite(STATUS_LED_PIN, lit ? HIGH : LOW);
  }

  if ((uint32_t)(now - lastTick) >= TICK_MS) {
    lastTick = now;
    if (phase == NO_PHASE) {
      Serial.println(F("STATE strips wait"));
    } else if (phase < STRIP_COUNT) {
      Serial.print(F("STATE strip "));
      Serial.print(STRIP_NAMES[phase]);
      Serial.println(lit ? F(" lit") : F(" dark"));
    } else {
      Serial.println(F("PASS strips R=1 G=1 B=1 Y=1"));
    }
  }
}
