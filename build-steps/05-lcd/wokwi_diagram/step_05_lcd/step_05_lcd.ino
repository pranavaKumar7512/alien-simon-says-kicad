// Step 05 (LCD) bench test: the Grove 16x2 LCD (JHD1804) on the Uno's I2C bus.
//
// WHAT IT TESTS: the LCD answers at I2C address 0x3E for every transfer (no NACK), the
// fixed row 0 text and the counting row 1 are written, and the count reaches 20 with
// zero failed transfers. A missing or crossed SDA/SCL wire makes the LCD NACK or the bus
// time out, so the verdict becomes FAIL.
//
// PINS (from the game firmware): LCD SDA A4, SCL A5 (hardware I2C). Address 0x3E.
// The LCD's +5 V and GND are NOT checked by this sketch (see README.md).
//
// HOW TO READ THE RESULT
//   Serial Monitor, 9600 baud: READY once, then one line every 250 ms:
//   "STATE lcd COUNT nnnn nack=0" while counting, then "PASS lcd COUNT 0020 nack=0".
//   A failed transfer prints "FAIL lcd nack=N" and stays failed.
//   LCD: row 0 "STEP 05 LCD TEST" (fixed), row 1 counts, then "PASS COUNT 0020" or "FAIL nack=N".
//   D13 (on-board LED), for a bench without the Serial Monitor:
//   slow blink (1 s period) = counting, fast blink (100 ms) = PASS,
//   3 flashes then a pause = FAIL.
//
// SAFETY (see README.md in this folder):
//   - This step needs only USB. USB and the 5 V supply must NEVER be connected at once.
//   - Startup: D5 and A2 are driven LOW (motor driver inputs), the four strips are
//     cleared. The servo is NOT attached; D9 and D10 are never used (Timer1 belongs
//     to the servo): no analogWrite, no Servo library.
#include <stdio.h>
#include <Wire.h>
#include <Adafruit_NeoPixel.h>

static const uint8_t LCD_ADDRESS = 0x3E;
static const uint8_t LCD_COLUMNS = 16;
static const char ROW0_TEXT[] = "STEP 05 LCD TEST";
static const uint16_t PASS_COUNT = 20;
static const uint16_t TICK_MS = 250;
static const uint8_t MOTOR_M1A_PIN = 5;
static const uint8_t MOTOR_M1B_PIN = A2;
static const uint8_t STRIP_PINS[4] = {2, 12, 4, 3};  // red, green, blue, yellow
static const uint8_t STRIP_PIXELS = 6;
static const uint8_t STATUS_LED_PIN = 13;

static uint16_t tickCount = 0;
static uint16_t nackCount = 0;
static uint32_t lastTick = 0;

static void quietOutputs() {
  // Motor driver inputs have no pull-downs: hold them LOW before anything else.
  pinMode(MOTOR_M1A_PIN, OUTPUT);
  digitalWrite(MOTOR_M1A_PIN, LOW);
  pinMode(MOTOR_M1B_PIN, OUTPUT);
  digitalWrite(MOTOR_M1B_PIN, LOW);
  // Clear the strips if any are wired (a later bench may have them).
  for (uint8_t s = 0; s < 4; ++s) {
    Adafruit_NeoPixel strip(STRIP_PIXELS, STRIP_PINS[s], NEO_GRB + NEO_KHZ800);
    strip.begin();
    strip.clear();
    strip.show();
  }
}

// One I2C transaction to the LCD. A NACK or a bus timeout is counted, never retried forever.
static bool lcdTransfer(uint8_t control, const uint8_t *data, uint8_t length) {
  Wire.beginTransmission(LCD_ADDRESS);
  Wire.write(control);
  for (uint8_t i = 0; i < length; ++i) Wire.write(data[i]);
  const bool ok = Wire.endTransmission() == 0;
  if (!ok) ++nackCount;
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

// Same command sequence and waits as the game firmware (Seeed Grove library style).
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

static void printCount(char *out, uint8_t size, const char *prefix) {
  snprintf(out, size, "%s%04u", prefix, (unsigned int)tickCount);
}

static void tick() {
  if (tickCount < PASS_COUNT) ++tickCount;

  // Row 0 is fixed; row 1 shows the count, then the verdict. A failure latched earlier
  // (nackCount > 0) is shown on row 1 from now on.
  lcdRow(0, ROW0_TEXT);
  char row1[LCD_COLUMNS + 1];
  if (nackCount > 0) {
    snprintf(row1, sizeof(row1), "FAIL nack=%u", (unsigned int)nackCount);
  } else if (tickCount >= PASS_COUNT) {
    printCount(row1, sizeof(row1), "PASS COUNT ");
  } else {
    printCount(row1, sizeof(row1), "COUNT ");
  }
  lcdRow(1, row1);

  // Serial line, repeated every tick. The verdict uses the count after this tick's writes.
  char line[64];
  if (nackCount > 0) {
    snprintf(line, sizeof(line), "FAIL lcd nack=%u count=%04u",
             (unsigned int)nackCount, (unsigned int)tickCount);
  } else if (tickCount >= PASS_COUNT) {
    snprintf(line, sizeof(line), "PASS lcd COUNT %04u nack=0", (unsigned int)tickCount);
  } else {
    snprintf(line, sizeof(line), "STATE lcd COUNT %04u nack=0", (unsigned int)tickCount);
  }
  Serial.println(line);
}

static void updateLed(uint32_t now) {
  bool on;
  if (nackCount > 0) {
    // 3 flashes (150 ms on / 150 ms off), then a pause up to a 2 s period.
    const uint16_t t = now % 2000;
    on = (t < 900) && ((t / 150) % 2 == 0);
  } else if (tickCount >= PASS_COUNT) {
    on = ((now / 100) % 2) != 0;  // fast blink
  } else {
    on = ((now / 500) % 2) != 0;  // slow blink, 1 s period
  }
  digitalWrite(STATUS_LED_PIN, on ? HIGH : LOW);
}

void setup() {
  quietOutputs();
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.begin(9600);
  Serial.println(F("READY step_05_lcd"));

  Wire.begin();
  Wire.setWireTimeout(25000UL, true);  // bound a stalled bus instead of hanging
  lcdInit();
  lastTick = millis();
}

void loop() {
  const uint32_t now = millis();
  if ((uint32_t)(now - lastTick) >= TICK_MS) {
    lastTick = now;
    tick();
  }
  updateLed(now);
}
