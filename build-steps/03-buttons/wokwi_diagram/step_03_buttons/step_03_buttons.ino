// Step 03 (buttons) bench test: the four play buttons on the stripboard.
//
// WHAT IT TESTS: each button, pressed once, pulls its own Uno pin LOW (INPUT_PULLUP)
// through its signal wire and the shared logic-GND wire. It also catches crossed
// wires: press the prompted buttons in order; an unexpected press fails the test.
//
// PINS (from the game firmware): RED D6, GREEN D7, BLUE D8, YELLOW A0.
// Start (A1) and its LED (A3) belong to step 04, not here.
//
// HOW TO READ THE RESULT
//   Serial Monitor, 9600 baud: a STATE line every 250 ms, R/G/B/Y = 1 once that
//   button was pressed; the line becomes "PASS buttons R=1 G=1 B=1 Y=1" when all four
//   were seen. The line repeats, so opening the monitor late still shows the verdict.
//   D13 (on-board LED), for a bench without the Serial Monitor: on while any button
//   is held; fast blink (100 ms on / 100 ms off) after PASS.
//
// SAFETY (see README.md in this folder):
//   - This step needs only USB. USB and the 5 V supply must NEVER be connected at once.
//   - Startup: D5 and A2 are driven LOW (motor driver inputs), the four strips are
//     cleared, the servo is NOT attached. D9 and D10 are never used here
//     (Timer1 belongs to the servo): no analogWrite, no Servo library.
#include <Adafruit_NeoPixel.h>

static const uint8_t BUTTON_COUNT = 4;
static const uint8_t BUTTON_PINS[BUTTON_COUNT] = {6, 7, 8, A0};
static const char BUTTON_LETTERS[BUTTON_COUNT] = {'R', 'G', 'B', 'Y'};
static const uint8_t STRIP_PINS[4] = {2, 12, 4, 3};  // red, green, blue, yellow
static const uint8_t STRIP_PIXELS = 6;
static const uint8_t MOTOR_M1A_PIN = 5;
static const uint8_t MOTOR_M1B_PIN = A2;
static const uint8_t STATUS_LED_PIN = 13;
static const uint32_t DEBOUNCE_MS = 25;
static const uint32_t REPORT_MS = 250;

bool rawPressed[BUTTON_COUNT];
bool stablePressed[BUTTON_COUNT];
bool stuckAtBoot[BUTTON_COUNT];
bool seen[BUTTON_COUNT];
uint32_t changedAt[BUTTON_COUNT];
uint32_t lastReport;
uint8_t nextButton;
bool wrongOrder;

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

static bool allSeen() {
  if (wrongOrder || nextButton != BUTTON_COUNT) return false;
  for (uint8_t i = 0; i < BUTTON_COUNT; ++i) {
    if (!seen[i] || stuckAtBoot[i]) return false;
  }
  return true;
}

static void report() {
  Serial.print(wrongOrder ? F("FAIL buttons") : (allSeen() ? F("PASS buttons") : F("STATE")));
  for (uint8_t i = 0; i < BUTTON_COUNT; ++i) {
    Serial.print(' ');
    Serial.print(BUTTON_LETTERS[i]);
    Serial.print('=');
    Serial.print(seen[i] ? 1 : 0);
  }
  for (uint8_t i = 0; i < BUTTON_COUNT; ++i) {
    if (stuckAtBoot[i]) {
      Serial.print(F(" STUCK_"));
      Serial.print(BUTTON_LETTERS[i]);
    }
  }
  if (!wrongOrder && nextButton < BUTTON_COUNT) {
    Serial.print(F(" NEXT="));
    Serial.print(BUTTON_LETTERS[nextButton]);
  }
  Serial.println();
}

void setup() {
  quietOutputs();
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.begin(9600);
  Serial.println(F("READY step_03_buttons"));

  const uint32_t now = millis();
  for (uint8_t i = 0; i < BUTTON_COUNT; ++i) {
    pinMode(BUTTON_PINS[i], INPUT_PULLUP);
    rawPressed[i] = digitalRead(BUTTON_PINS[i]) == LOW;
    stablePressed[i] = rawPressed[i];
    stuckAtBoot[i] = rawPressed[i];  // LOW at boot: wire shorted to GND or button held
    seen[i] = false;
    changedAt[i] = now;
  }
  lastReport = now;
}

void loop() {
  const uint32_t now = millis();
  bool anyHeld = false;
  for (uint8_t i = 0; i < BUTTON_COUNT; ++i) {
    const bool sampled = digitalRead(BUTTON_PINS[i]) == LOW;
    if (sampled != rawPressed[i]) {
      rawPressed[i] = sampled;
      changedAt[i] = now;
    }
    if (stablePressed[i] != rawPressed[i] && (uint32_t)(now - changedAt[i]) >= DEBOUNCE_MS) {
      stablePressed[i] = rawPressed[i];
      if (stablePressed[i]) {
        if (!wrongOrder && nextButton < BUTTON_COUNT && i == nextButton && !stuckAtBoot[i]) {
          seen[i] = true;
          ++nextButton;
        } else {
          wrongOrder = true;
        }
      } else {
        stuckAtBoot[i] = false;  // released at least once: no longer stuck
      }
    }
    if (stablePressed[i]) anyHeld = true;
  }

  if (allSeen()) {
    digitalWrite(STATUS_LED_PIN, ((now / 100) % 2) ? HIGH : LOW);
  } else {
    digitalWrite(STATUS_LED_PIN, anyHeld ? HIGH : LOW);
  }

  if ((uint32_t)(now - lastReport) >= REPORT_MS) {
    lastReport = now;
    report();
  }
}
