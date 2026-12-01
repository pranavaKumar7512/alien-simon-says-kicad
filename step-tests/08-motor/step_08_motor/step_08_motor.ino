// Step 08 (motor) bench test: the MAKER MDD3A driver (inputs D5 = M1A, A2 = M1B) and the
// FIT0458 motor. Runs in six numbered stages; each stage waits for a GO (red play button,
// or a serial 'g' for the simulator) and nothing moves before that.
//
// WHAT IT TESTS: the sequence of the game's motor gates (see ../../alien-simon-says
// README "Motor gates" and motor_drive_config.h), with bench limits:
//   1 METER      both inputs LOW, motor disconnected: meter M1A/M1B to GND.
//   2 WIRE TAP   motor disconnected: D5 HIGH (A2 LOW) for 300 ms, then A2 HIGH (D5 LOW)
//                for 300 ms. Each tap is a steady level so the simulator can read it.
//   3 BURST FWD  motor disconnected: forward burst on D5 (analogWrite, duty <= 51, 500 ms).
//   4 BURST REV  motor disconnected: reverse burst on A2 (software PWM, duty <= 51, 500 ms).
//   5 UNLOADED   motor connected, no load: forward burst, 500 ms, duty <= 51.
//   6 LOADED     motor connected, with the load attached: same forward burst, 500 ms.
// A 'PASS motor' line means the stages ran in order. It does NOT show that the motor turned:
// the sketch has no sensor for that. Watch the motor yourself (README).
//
// PINS (from the game firmware): M1A D5, M1B A2, play button 1 D6 (step 03), status LED D13,
// strips D2/D12/D4/D3 (cleared), LCD on I2C A4/A5 at 0x3E (step 05; not a verdict input).
// Timer1 belongs to the servo: no analogWrite on D9/D10, no Servo library.
//
// HOW TO READ THE RESULT
//   Serial Monitor, 9600 baud: "WAIT_GO n=k ..." every 250 ms while a stage waits; during a
//   stage, marker lines (TAP_M1A_HIGH, TAP_M1B_HIGH, BURST_FWD, BURST_REV) and then the
//   next WAIT_GO. After the last stage: "PASS motor ..." repeated.
//   D13: slow blink (1 s) = waiting for GO; solid = a drive stage is running;
//   fast blink (100 ms) = all stages done. The sketch has no FAIL code for the motor.
//   LCD (step 05 part): row 0 "STEP 08 MOTOR", row 1 the stage.
//
// SAFETY (see README.md in this folder):
//   - Never power the strips, servo or motor from USB. USB and the 5 V supply must NEVER
//     be connected at once. The motor needs the external supply (README procedure).
//   - Startup: D5 and A2 driven LOW, strips cleared, no motion before GO.
//   - Bench limits: duty <= 51 of 255 (20 %), each burst <= 1000 ms, both inputs LOW
//     after every stage. The WIRE TAP holds a full-level input for 300 ms with the motor
//     disconnected: this is a wiring check, not a drive, and is the only full-level output.
#include <stdio.h>
#include <Wire.h>
#include <Adafruit_NeoPixel.h>

static const uint8_t M1A_PIN = 5;              // Timer0 PWM: forward drive
static const uint8_t M1B_PIN = A2;             // digital; reverse by software PWM
static const uint8_t RED_BUTTON_PIN = 6;       // play button 1 (step 03): GO on press
static const uint8_t STATUS_LED_PIN = 13;
static const uint8_t STRIP_PINS[4] = {2, 12, 4, 3};  // red, green, blue, yellow
static const uint8_t STRIP_PIXELS = 6;
static const uint8_t LCD_ADDRESS = 0x3E;
static const uint8_t LCD_COLUMNS = 16;

// Bench limits (howto.md). Deliberately below the game's values in game_settings.h.
static const uint8_t DUTY_MAX = 51;            // 20 % of the 255 analogWrite range
static const uint16_t BURST_MS = 500;          // one burst
static const uint16_t BURST_CAP_MS = 1000;     // hard cap, never exceeded
static const uint16_t TAP_MS = 300;            // wiring tap (full level, motor disconnected)
static const uint16_t RAMP_UP_MS = 150;
static const uint16_t RAMP_DOWN_MS = 100;
static const uint16_t REVERSE_PERIOD_US = 10000;  // software PWM period on A2 (100 Hz)
static const uint16_t DEBOUNCE_MS = 25;
static const uint16_t REPORT_MS = 250;
#if BURST_MS > BURST_CAP_MS
#error "BURST_MS must not exceed BURST_CAP_MS"
#endif
#if RAMP_UP_MS + RAMP_DOWN_MS > BURST_MS
#error "ramps must fit inside one burst"
#endif

enum Stage : uint8_t {
  STAGE_METER = 1,
  STAGE_TAP = 2,
  STAGE_FWD = 3,
  STAGE_REV = 4,
  STAGE_UNLOADED = 5,
  STAGE_LOADED = 6,
  STAGE_DONE = 7
};

static uint8_t stage = STAGE_METER;
static uint32_t lastReport = 0;
static uint16_t nackCount = 0;
static bool buttonRaw = false;
static bool buttonStable = false;
static uint32_t buttonChangedAt = 0;

static const char *stageName(uint8_t s) {
  switch (s) {
    case STAGE_METER: return "1 METER";
    case STAGE_TAP: return "2 WIRE TAP";
    case STAGE_FWD: return "3 BURST FWD";
    case STAGE_REV: return "4 BURST REV";
    case STAGE_UNLOADED: return "5 UNLOADED";
    case STAGE_LOADED: return "6 LOADED";
    default: return "DONE";
  }
}

static void quietOutputs() {
  // Motor driver inputs have no pull-downs: hold them LOW before anything else.
  pinMode(M1A_PIN, OUTPUT);
  digitalWrite(M1A_PIN, LOW);
  pinMode(M1B_PIN, OUTPUT);
  digitalWrite(M1B_PIN, LOW);
  // Clear the strips if any are wired (a later bench may have them).
  for (uint8_t s = 0; s < 4; ++s) {
    Adafruit_NeoPixel strip(STRIP_PIXELS, STRIP_PINS[s], NEO_GRB + NEO_KHZ800);
    strip.begin();
    strip.clear();
    strip.show();
  }
}

static void inputsLow() {
  analogWrite(M1A_PIN, 0);
  digitalWrite(M1A_PIN, LOW);
  digitalWrite(M1B_PIN, LOW);
}

// One I2C transaction to the LCD. A NACK is counted and never blocks the test verdict.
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

static void lcdRow(uint8_t row, const char *text) {
  uint8_t cells[LCD_COLUMNS];
  uint8_t i = 0;
  for (; i < LCD_COLUMNS && text[i] != '\0'; ++i) cells[i] = (uint8_t)text[i];
  for (; i < LCD_COLUMNS; ++i) cells[i] = ' ';
  if (!lcdCommand(row == 0 ? 0x80 : 0xC0)) return;
  lcdTransfer(0x40, cells, LCD_COLUMNS);  // Seeed Grove library: data control byte
}

// Same command sequence and waits as step 05 (Seeed Grove library style).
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

static void lcdShowStage(uint8_t s) {
  lcdRow(0, "STEP 08 MOTOR");
  char row1[LCD_COLUMNS + 1];
  if (s == STAGE_DONE) {
    snprintf(row1, sizeof(row1), "PASS motor");
  } else {
    snprintf(row1, sizeof(row1), "%s", stageName(s));
  }
  lcdRow(1, row1);
}

// Pressed once per debounced falling edge of the red play button.
static bool buttonPressedOnce() {
  const bool sampled = digitalRead(RED_BUTTON_PIN) == LOW;
  const uint32_t now = millis();
  if (sampled != buttonRaw) {
    buttonRaw = sampled;
    buttonChangedAt = now;
  }
  if (buttonStable != buttonRaw && (uint32_t)(now - buttonChangedAt) >= DEBOUNCE_MS) {
    buttonStable = buttonRaw;
    if (buttonStable) return true;
  }
  return false;
}

// GO: a debounced red button press, or a serial 'g' (used by the simulator).
static bool goRequested() {
  bool go = buttonPressedOnce();
  while (Serial.available()) {
    if (Serial.read() == 'g') go = true;
  }
  return go;
}

// Triangular profile: ramp up, hold at DUTY_MAX, ramp down. t and total in ms.
static uint8_t dutyProfile(uint32_t t, uint32_t total) {
  if (t < RAMP_UP_MS) return (uint8_t)((uint32_t)DUTY_MAX * (t + 1UL) / RAMP_UP_MS);
  const uint32_t remain = total - t;
  if (remain <= RAMP_DOWN_MS) return (uint8_t)((uint32_t)DUTY_MAX * remain / RAMP_DOWN_MS);
  return DUTY_MAX;
}

// One burst of up to BURST_CAP_MS. reverse=false drives D5 (analogWrite); reverse=true
// software-PWMs A2 with M1A LOW. Both inputs LOW again at the end.
static void driveBurst(bool reverse, uint16_t totalMs) {
  if (totalMs > BURST_CAP_MS) totalMs = BURST_CAP_MS;
  const uint32_t start = millis();
  uint32_t lastPrint = 0;
  digitalWrite(STATUS_LED_PIN, HIGH);
  while (true) {
    const uint32_t t = millis() - start;
    if (t >= totalMs) break;
    const uint8_t duty = dutyProfile(t, totalMs);
    if (!reverse) {
      analogWrite(M1A_PIN, duty);
      delay(5);
    } else {
      digitalWrite(M1A_PIN, LOW);
      const uint16_t onUs = (uint16_t)((uint32_t)duty * REVERSE_PERIOD_US / 255UL);
      if (onUs > 0) {
        digitalWrite(M1B_PIN, HIGH);
        delayMicroseconds(onUs);
      }
      digitalWrite(M1B_PIN, LOW);
      delayMicroseconds(REVERSE_PERIOD_US - onUs);
    }
    if ((uint32_t)(millis() - lastPrint) >= 100UL) {
      lastPrint = millis();
      Serial.print(reverse ? F("BURST_REV") : F("BURST_FWD"));
      Serial.print(F(" t="));
      Serial.print(t);
      Serial.print(F(" duty="));
      Serial.println(duty);
    }
  }
  inputsLow();
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.println(reverse ? F("BURST_REV_END") : F("BURST_FWD_END"));
}

// Full-level wiring tap, motor disconnected: one input HIGH for TAP_MS, the other LOW.
static void wireTap() {
  inputsLow();
  const uint32_t start = millis();
  uint32_t lastPrint = 0;
  digitalWrite(STATUS_LED_PIN, HIGH);
  digitalWrite(M1A_PIN, HIGH);
  while ((uint32_t)(millis() - start) < TAP_MS) {
    if ((uint32_t)(millis() - lastPrint) >= 50UL) {
      lastPrint = millis();
      Serial.println(F("TAP_M1A_HIGH"));
    }
  }
  inputsLow();
  delay(100);
  digitalWrite(M1B_PIN, HIGH);
  const uint32_t startB = millis();
  lastPrint = 0;
  while ((uint32_t)(millis() - startB) < TAP_MS) {
    if ((uint32_t)(millis() - lastPrint) >= 50UL) {
      lastPrint = millis();
      Serial.println(F("TAP_M1B_HIGH"));
    }
  }
  inputsLow();
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.println(F("TAP_DONE"));
}

static void runStage(uint8_t s) {
  switch (s) {
    case STAGE_METER:
      inputsLow();  // no motion: the operator meters M1A and M1B now
      break;
    case STAGE_TAP:
      wireTap();
      break;
    case STAGE_FWD:
      driveBurst(false, BURST_MS);
      break;
    case STAGE_REV:
      driveBurst(true, BURST_MS);
      break;
    case STAGE_UNLOADED:
      driveBurst(false, BURST_MS);
      break;
    case STAGE_LOADED:
      driveBurst(false, BURST_MS);
      break;
    default:
      break;
  }
}

void setup() {
  quietOutputs();
  pinMode(RED_BUTTON_PIN, INPUT_PULLUP);
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.begin(9600);
  Serial.println(F("READY step_08_motor"));
  Wire.begin();
  lcdInit();
  lcdShowStage(stage);
  lastReport = millis();
}

void loop() {
  const uint32_t now = millis();
  if (stage == STAGE_DONE) {
    // Fast blink, and the verdict line repeats so a late Serial Monitor still sees it.
    digitalWrite(STATUS_LED_PIN, ((now / 100) % 2) ? HIGH : LOW);
    if ((uint32_t)(now - lastReport) >= REPORT_MS) {
      lastReport = now;
      Serial.print(F("PASS motor stages=6 sequence_done motion_not_sensed lcd_nack="));
      Serial.println(nackCount);
    }
    return;
  }

  // Waiting for GO: slow blink, and the stage line repeats.
  digitalWrite(STATUS_LED_PIN, ((now / 500) % 2) ? HIGH : LOW);
  if ((uint32_t)(now - lastReport) >= REPORT_MS) {
    lastReport = now;
    Serial.print(F("WAIT_GO n="));
    Serial.print(stage);
    Serial.print(F(" "));
    Serial.println(stageName(stage));
  }
  if (goRequested()) {
    const uint8_t current = stage;
    stage = current + 1;
    runStage(current);
    lcdShowStage(stage);
    lastReport = millis();
  }
}
