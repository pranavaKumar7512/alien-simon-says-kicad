// Step 04 (Start button) bench test: the Start button on A1 and its ring LED on A3.
//
// WHAT IT TESTS: the Start button, pressed once, pulls A1 LOW (INPUT_PULLUP) through its
// signal wire and the shared logic-GND wire, and the ring LED on A3 lights for 500 ms after
// each press (the same timing as the game's START_LED_BLINK_MS).
//
// PINS (from the game firmware): START button A1 (active LOW), START LED A3 (active HIGH).
// Strips, motor and servo are not used here; they are only cleared / kept off at boot.
//
// HOW TO READ THE RESULT
//   Serial Monitor, 9600 baud: a STATE line every 250 ms. START=1 once a press was seen,
//   LED=1 once the sketch drove A3 HIGH after that press. The line becomes
//   "PASS start START=1 LED=1" when both are true. The line repeats.
//   D13 (on-board LED), for a bench without the Serial Monitor:
//     slow blink (500 ms on / 500 ms off) = waiting for a press;
//     fast blink (100 ms on / 100 ms off) = PASS;
//     three short flashes, then a pause    = FAIL (Start was LOW at boot: STUCK_START).
//
// SAFETY (see README.md in this folder):
//   - This step needs only USB. USB and the 5 V supply must NEVER be connected at once.
//   - Startup: D5 and A2 are driven LOW (motor driver inputs), the four strips are cleared,
//     the servo is NOT attached. D9 and D10 are never used here (Timer1 belongs to the
//     servo): no analogWrite, no Servo library.
#include <Adafruit_NeoPixel.h>

static const uint8_t START_BUTTON_PIN = A1;
static const uint8_t START_LED_PIN = A3;
static const uint32_t DEBOUNCE_MS = 25;
static const uint32_t LED_LIT_MS = 500;  // same as the game's START_LED_BLINK_MS
static const uint32_t REPORT_MS = 250;

static const uint8_t STRIP_PINS[4] = {2, 12, 4, 3};  // red, green, blue, yellow
static const uint8_t STRIP_PIXELS = 6;
static const uint8_t MOTOR_M1A_PIN = 5;
static const uint8_t MOTOR_M1B_PIN = A2;
static const uint8_t STATUS_LED_PIN = 13;

bool rawPressed;
bool stablePressed;
bool stuckAtBoot;
bool pressSeen;
bool ledSeen;
bool ledLit;
uint32_t changedAt;
uint32_t ledUntil;
uint32_t lastReport;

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

static bool passing() {
  return pressSeen && ledSeen && !stuckAtBoot;
}

static void report() {
  Serial.print(passing() ? F("PASS start") : F("STATE"));
  Serial.print(F(" START="));
  Serial.print(pressSeen ? 1 : 0);
  Serial.print(F(" LED="));
  Serial.print(ledSeen ? 1 : 0);
  if (stuckAtBoot) Serial.print(F(" STUCK_START"));
  Serial.println();
}

static void updateStatusLed(uint32_t now) {
  bool on;
  if (stuckAtBoot) {
    // FAIL code: three short flashes, then a pause (period 2000 ms).
    const uint32_t t = now % 2000UL;
    on = (t < 100) || (t >= 300 && t < 400) || (t >= 600 && t < 700);
  } else if (passing()) {
    on = ((now / 100UL) % 2) != 0;  // fast blink
  } else {
    on = ((now / 500UL) % 2) != 0;  // slow blink: waiting
  }
  digitalWrite(STATUS_LED_PIN, on ? HIGH : LOW);
}

void setup() {
  quietOutputs();
  pinMode(START_LED_PIN, OUTPUT);
  digitalWrite(START_LED_PIN, LOW);
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.begin(9600);
  Serial.println(F("READY step_04_start"));

  pinMode(START_BUTTON_PIN, INPUT_PULLUP);
  const uint32_t now = millis();
  rawPressed = digitalRead(START_BUTTON_PIN) == LOW;
  stablePressed = rawPressed;
  stuckAtBoot = rawPressed;  // LOW at boot: wire shorted to GND or button held
  pressSeen = false;
  ledSeen = false;
  ledLit = false;
  changedAt = now;
  ledUntil = 0;
  lastReport = now;
}

void loop() {
  const uint32_t now = millis();

  const bool sampled = digitalRead(START_BUTTON_PIN) == LOW;
  if (sampled != rawPressed) {
    rawPressed = sampled;
    changedAt = now;
  }
  if (stablePressed != rawPressed && (uint32_t)(now - changedAt) >= DEBOUNCE_MS) {
    stablePressed = rawPressed;
    if (stablePressed) {
      pressSeen = true;
      ledUntil = now + LED_LIT_MS;  // the LED lights for 500 ms after each press
    } else {
      stuckAtBoot = false;  // released at least once: no longer stuck
    }
  }

  ledLit = (int32_t)(now - ledUntil) < 0;
  digitalWrite(START_LED_PIN, ledLit ? HIGH : LOW);
  if (ledLit) ledSeen = true;

  updateStatusLed(now);

  if ((uint32_t)(now - lastReport) >= REPORT_MS) {
    lastReport = now;
    report();
  }
}
