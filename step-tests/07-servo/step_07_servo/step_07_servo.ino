// Step 07 (servo) bench test: one slow out-and-back of the FS5106B servo on Uno D9.
//
// WHAT IT TESTS: the servo signal on D9 drives the arm within the game's travel,
// at the game's speed, and returns to rest. Timer1 generates the pulses exactly as
// the game firmware does (OCR1A, 50 Hz, 0.5 us per tick). Verdict is printed as STATE
// and PASS lines, and shown on D13.
//
// ARMING (the deliberate act; see README.md):
//   Boot: the servo is NOT attached, D9 is not touched, D13 fast-blinks for 10 s.
//   Only then does the sketch attach the servo and move it. Disconnecting the supply
//   or pressing reset cancels the test (a reset starts the warning again).
//
// MOTION (game values, firmware-local copy of game_settings.h / servo_celebration_config.h):
//   rest 90 deg = 1500 us, extend 0 deg = 2300 us (SERVO_REVERSED 1), full travel
//   700..2300 us takes SERVO_TRAVEL_MS 2500 ms, so 1500 -> 2300 us takes about 1250 ms.
//   One out, a 1000 ms hold, one back, then detach. Nothing beyond 1500..2300 us.
//
// PINS: servo D9 (Timer1, OC1A). No analogWrite on D9 or D10. No Servo library.
//   D5 and A2 are the motor driver inputs: held LOW for the whole run.
//   The four strips are cleared (they are not part of this step's test).
//
// D13 CODES: fast blink 100 ms on / 100 ms off during the 10 s warning and after PASS;
//   steady on while the arm is moving; off while detached and before the warning.
//   This sketch never uses the LCD, even on a bench that has it: D13 is the only verdict.
//
// SERIAL 9600: READY, then repeating STATE lines and a repeating PASS line.
#include <Adafruit_NeoPixel.h>

static const uint8_t SERVO_PIN = 9;                // Timer1 OC1A
static const uint8_t MOTOR_M1A_PIN = 5;
static const uint8_t MOTOR_M1B_PIN = A2;
static const uint8_t STATUS_LED_PIN = 13;
static const uint8_t STRIP_PINS[4] = {2, 12, 4, 3};
static const uint8_t STRIP_PIXELS = 6;

static const uint32_t WARNING_MS = 10000UL;        // fast blink before any motion
static const uint32_t HOLD_MS = 1000UL;            // time out at the extend position
static const uint32_t SERVO_TRAVEL_MS = 2500UL;    // SERVO_TRAVEL_MS in game_settings.h
static const uint16_t REST_US = 1500U;             // 90 deg
static const uint16_t EXTEND_US = 2300U;           // 0 deg, reversed (game SERVO_REVERSED 1)
static const uint16_t FULL_SPAN_US = 2300U - 700U; // full travel between the two game stops
static const uint32_t STEP_MS = 20UL;              // one pulse update every 20 ms
static const uint32_t REPORT_MS = 250UL;

enum Phase : uint8_t { WARNING, OUT, HOLD, BACK, REST_HOLD, DONE };
static Phase phase = WARNING;
static uint32_t phaseStartedAt = 0;
static uint32_t lastStepAt = 0;
static uint32_t lastReport = 0;
static uint16_t currentUs = REST_US;
static uint16_t fromUs = REST_US;
static uint16_t toUs = REST_US;
static uint32_t moveMs = 0;
static bool servoAttached = false;

static const char *phaseName() {
  switch (phase) {
    case WARNING: return "WARNING";
    case OUT: return "OUT";
    case HOLD: return "HOLD";
    case BACK: return "BACK";
    case REST_HOLD: return "REST_HOLD";
    default: return "DONE";
  }
}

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

// Timer1 Fast PWM mode 14, prescaler 8, TOP = ICR1 = 39999: 50 Hz, 0.5 us per tick.
// Same register setup as the game firmware (initializeServoPwm).
static void attachServo(uint16_t pulseUs) {
  pinMode(SERVO_PIN, OUTPUT);
  TCCR1A = 0;
  TCCR1B = 0;
  TCNT1 = 0;
  ICR1 = 39999U;
  OCR1A = (uint16_t)(pulseUs * 2U);
  TCCR1A = _BV(COM1A1) | _BV(WGM11);
  TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS11);
  servoAttached = true;
}

// Stop Timer1 output and let D9 go to input: the arm is then unpowered by the signal.
static void detachServo() {
  TCCR1A = 0;
  TCCR1B = 0;
  pinMode(SERVO_PIN, INPUT);
  servoAttached = false;
}

static void writePulse(uint16_t pulseUs) {
  // Only the game's travel: 1500 us (rest) to 2300 us (extend) inclusive.
  if (pulseUs < REST_US) pulseUs = REST_US;
  if (pulseUs > EXTEND_US) pulseUs = EXTEND_US;
  currentUs = pulseUs;
  if (servoAttached) OCR1A = (uint16_t)(pulseUs * 2U);
}

static void startMove(uint16_t toPulse, Phase next) {
  fromUs = currentUs;
  toUs = toPulse;
  // Constant speed: full travel takes SERVO_TRAVEL_MS.
  const uint16_t delta = (fromUs > toUs) ? (fromUs - toUs) : (toUs - fromUs);
  moveMs = SERVO_TRAVEL_MS * delta / FULL_SPAN_US;
  if (moveMs == 0) moveMs = 1;
  phase = next;
  phaseStartedAt = millis();
}

static void report() {
  Serial.print(phase == DONE ? F("PASS servo") : F("STATE"));
  Serial.print(F(" phase="));
  Serial.print(phaseName());
  Serial.print(F(" pulse_us="));
  Serial.print(currentUs);
  Serial.print(F(" OCR1A="));
  Serial.println(servoAttached ? OCR1A : 0);
}

void setup() {
  quietOutputs();
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  // D9 is deliberately not touched here: the servo stays unattached through the warning.
  Serial.begin(9600);
  Serial.println(F("READY step_07_servo"));
  phaseStartedAt = millis();
  lastStepAt = phaseStartedAt;
  lastReport = phaseStartedAt;
}

void loop() {
  const uint32_t now = millis();

  switch (phase) {
    case WARNING:
      // Fast blink during the warning; attach and start the move only after it ends.
      digitalWrite(STATUS_LED_PIN, ((now / 100) % 2) ? HIGH : LOW);
      if ((uint32_t)(now - phaseStartedAt) >= WARNING_MS) {
        currentUs = REST_US;
        attachServo(REST_US);
        startMove(EXTEND_US, OUT);
      }
      break;

    case OUT:
    case BACK:
      digitalWrite(STATUS_LED_PIN, HIGH);
      if ((uint32_t)(now - lastStepAt) >= STEP_MS) {
        lastStepAt = now;
        const uint32_t elapsed = now - phaseStartedAt;
        if (elapsed >= moveMs) {
          writePulse(toUs);
          if (phase == OUT) {
            phase = HOLD;
            phaseStartedAt = now;
          } else {
            phase = REST_HOLD;
            phaseStartedAt = now;
          }
        } else {
          const int32_t span = (int32_t)toUs - (int32_t)fromUs;
          writePulse((uint16_t)((int32_t)fromUs + span * (int32_t)elapsed / (int32_t)moveMs));
        }
      }
      break;

    case HOLD:
      digitalWrite(STATUS_LED_PIN, HIGH);
      if ((uint32_t)(now - phaseStartedAt) >= HOLD_MS) {
        startMove(REST_US, BACK);
      }
      break;

    case REST_HOLD:
      digitalWrite(STATUS_LED_PIN, HIGH);
      // Allow at least five complete 20 ms frames after the final write.
      if ((uint32_t)(now - phaseStartedAt) >= 100UL) {
        detachServo();
        phase = DONE;
        phaseStartedAt = now;
      }
      break;

    case DONE:
      // Fast blink = done, as after PASS in the other step tests.
      digitalWrite(STATUS_LED_PIN, ((now / 100) % 2) ? HIGH : LOW);
      break;
  }

  if ((uint32_t)(now - lastReport) >= REPORT_MS) {
    lastReport = now;
    report();
  }
}
