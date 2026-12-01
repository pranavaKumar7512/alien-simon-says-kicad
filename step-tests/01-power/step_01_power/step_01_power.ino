// Step 01 (power) bench test: the Uno runs, and nothing else is checked by software.
//
// WHAT IT TESTS: that the Uno boots and runs its sketch. The step has no signal wires,
// so nothing here can sense the +5 V or GND wiring. PASS is unconditional once the
// sketch runs; the real checks are the meter checks in README.md.
//
// PINS: none used except the on-board LED (D13). D5 and A2 (motor driver inputs) are
// driven LOW at boot. The four strip pins are cleared. D9 and D10 are never used
// (Timer1 belongs to the servo): no analogWrite, no Servo library.
//
// HOW TO READ THE RESULT
//   Serial Monitor, 9600 baud: "READY step_01_power", then "PASS power uno_alive" every 250 ms.
//   D13 (on-board LED), for a bench without the Serial Monitor: 1 s on / 1 s off = sketch running.
//
// SAFETY (see README.md): USB and the 5 V supply must NEVER be connected at once.
#include <Adafruit_NeoPixel.h>

static const uint8_t STRIP_PINS[4] = {2, 12, 4, 3};  // red, green, blue, yellow
static const uint8_t STRIP_PIXELS = 6;
static const uint8_t MOTOR_M1A_PIN = 5;
static const uint8_t MOTOR_M1B_PIN = A2;
static const uint8_t STATUS_LED_PIN = 13;
static const uint32_t REPORT_MS = 250;
static const uint32_t BLINK_MS = 1000;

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

void setup() {
  quietOutputs();
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.begin(9600);
  Serial.println(F("READY step_01_power"));
  lastReport = millis();
}

void loop() {
  const uint32_t now = millis();
  digitalWrite(STATUS_LED_PIN, ((now / BLINK_MS) % 2) ? HIGH : LOW);
  if ((uint32_t)(now - lastReport) >= REPORT_MS) {
    lastReport = now;
    Serial.println(F("PASS power uno_alive"));
  }
}
