// Step 02 (sound) bench test: the DFPlayer Mini and the speaker.
//
// WHAT IT TESTS: the Uno talks to the DFPlayer over a serial link. D11 (TX) goes
// through the 1 kOhm resistor R1 to the DFPlayer RX; the DFPlayer TX comes back to D10.
// The sketch sends one set-volume command and one play-track-1 command, then waits for
// the DFPlayer's "play finished" reply. That reply means the module received the play
// command, read the card and played the track to its end. It does NOT prove the speaker
// is loud or clear: listen for the track on the bench.
//
// PINS (from the game firmware): DFPlayer TX -> D10 (SoftwareSerial RX),
// Uno TX D11 -> 1 kOhm -> DFPlayer RX, status LED on D13.
// The DFPlayer, its card and the speaker are off the Uno; track 1 is 0001-button1.mp3.
//
// HOW TO READ THE RESULT
//   Serial Monitor, 9600 baud: the play command as bytes sent to the DFPlayer
//   (7E FF 06 12 00 00 01 FE E8 EF = play track 1), then a STATE line every 250 ms.
//   The line becomes "PASS sound track=1 vol=3 ..." when the DFPlayer reports that
//   track 1 finished. It repeats, so a late Serial Monitor still shows the verdict.
//   It becomes "FAIL sound ..." if no finish reply arrives within 15 s.
//   D13 (on-board LED), for a bench without the Serial Monitor:
//     slow blink (500 ms on/off)  = waiting for the DFPlayer
//     fast blink (100 ms on/off)  = PASS (track finished)
//     3 short flashes, then pause = FAIL (no reply)
//
// SAFETY (see README.md in this folder):
//   - This step needs only USB. USB and the 5 V supply must NEVER be connected at once.
//   - Startup: D5 and A2 are driven LOW (motor driver inputs), the four strips are
//     cleared, the servo is NOT attached. D9 is never touched and no analogWrite is
//     used (Timer1 belongs to the servo). D10 is the DFPlayer reply line (SoftwareSerial).
//   - Volume is set to 3 of 30 for the bench (the game uses up to 30).
#include <Adafruit_NeoPixel.h>
#include <SoftwareSerial.h>

static const uint8_t MP3_RX_PIN = 10;  // Uno RX <- DFPlayer TX
static const uint8_t MP3_TX_PIN = 11;  // Uno TX -> 1 kOhm -> DFPlayer RX
static const uint8_t STRIP_PINS[4] = {2, 12, 4, 3};  // red, green, blue, yellow
static const uint8_t STRIP_PIXELS = 6;
static const uint8_t MOTOR_M1A_PIN = 5;
static const uint8_t MOTOR_M1B_PIN = A2;
static const uint8_t STATUS_LED_PIN = 13;

static const uint8_t TEST_TRACK = 1;     // 0001-button1.mp3 on the card
static const uint8_t TEST_VOLUME = 3;    // low commissioning volume
static const uint32_t DFPLAYER_BOOT_MS = 1500;  // the module needs about 1-2 s after power-up
static const uint32_t COMMAND_GAP_MS = 200;
static const uint32_t PLAY_TIMEOUT_MS = 15000;
static const uint32_t REPORT_MS = 250;
static const uint8_t FRAME_LEN = 10;
static const uint8_t DFPLAYER_PLAY_FINISHED = 0x3D;

SoftwareSerial mp3Serial(MP3_RX_PIN, MP3_TX_PIN);

uint8_t volumeFrame[FRAME_LEN];
uint8_t playFrame[FRAME_LEN];
uint8_t replyBuf[FRAME_LEN];
uint8_t replyCount;
bool finishedSeen;
uint16_t finishedTrack;
bool timedOut;
uint32_t startedAt;
uint32_t timeoutAt;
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

// DFPlayer 10-byte command frame: 7E FF 06 cmd 00 paramHi paramLo checksumHi checksumLo EF.
// The checksum is 0 minus the sum of bytes 1..6, as 16 bits.
static void buildFrame(uint8_t cmd, uint16_t param, uint8_t f[FRAME_LEN]) {
  f[0] = 0x7E;
  f[1] = 0xFF;
  f[2] = 0x06;
  f[3] = cmd;
  f[4] = 0x00;  // no ACK requested
  f[5] = (uint8_t)(param >> 8);
  f[6] = (uint8_t)(param & 0xFF);
  uint16_t sum = 0;
  for (uint8_t i = 1; i <= 6; ++i) sum = (uint16_t)(sum + f[i]);
  const uint16_t checksum = (uint16_t)(0U - sum);
  f[7] = (uint8_t)(checksum >> 8);
  f[8] = (uint8_t)(checksum & 0xFF);
  f[9] = 0xEF;
}

static void printFrame(const uint8_t f[FRAME_LEN]) {
  for (uint8_t i = 0; i < FRAME_LEN; ++i) {
    if (i) Serial.print(' ');
    if (f[i] < 0x10) Serial.print('0');
    Serial.print(f[i], HEX);
  }
}

// Collects 10-byte replies from the DFPlayer; a complete "finished" reply sets finishedSeen.
static void readReplies() {
  while (mp3Serial.available()) {
    const uint8_t b = (uint8_t)mp3Serial.read();
    if (replyCount == 0 && b != 0x7E) continue;  // resync on the start byte
    replyBuf[replyCount++] = b;
    if (replyCount < FRAME_LEN) continue;
    replyCount = 0;
    if (replyBuf[0] != 0x7E || replyBuf[1] != 0xFF || replyBuf[2] != 0x06 || replyBuf[9] != 0xEF) continue;
    uint16_t sum = 0;
    for (uint8_t i = 1; i <= 6; ++i) sum = (uint16_t)(sum + replyBuf[i]);
    const uint16_t checksum = (uint16_t)(0U - sum);
    const uint16_t received = ((uint16_t)replyBuf[7] << 8) | replyBuf[8];
    const uint16_t track = ((uint16_t)replyBuf[5] << 8) | replyBuf[6];
    if (checksum == received && replyBuf[3] == DFPLAYER_PLAY_FINISHED && track == TEST_TRACK) {
      finishedSeen = true;
      finishedTrack = track;
    }
  }
}

static void report() {
  if (finishedSeen) {
    Serial.print(F("PASS sound track="));
    Serial.print(TEST_TRACK);
    Serial.print(F(" vol="));
    Serial.print(TEST_VOLUME);
    Serial.print(F(" cmd="));
    printFrame(playFrame);
    Serial.print(F(" finished="));
    Serial.print(finishedTrack);
  } else if (timedOut) {
    Serial.print(F("FAIL sound no finish reply from DFPlayer within 15 s: check R1, the RX/TX wires, the card and the speaker"));
  } else {
    Serial.print(F("STATE sound track="));
    Serial.print(TEST_TRACK);
    Serial.print(F(" vol="));
    Serial.print(TEST_VOLUME);
    Serial.print(F(" finished=0 cmd="));
    printFrame(playFrame);
  }
  Serial.println();
}

void setup() {
  quietOutputs();
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  Serial.begin(9600);
  Serial.println(F("READY step_02_sound"));

  mp3Serial.begin(9600);
  delay(DFPLAYER_BOOT_MS);

  buildFrame(0x06, TEST_VOLUME, volumeFrame);  // set volume
  buildFrame(0x12, TEST_TRACK, playFrame);     // play folder track 1
  Serial.print(F("TX volume "));
  printFrame(volumeFrame);
  Serial.println();
  mp3Serial.write(volumeFrame, FRAME_LEN);
  delay(COMMAND_GAP_MS);
  Serial.print(F("TX play "));
  printFrame(playFrame);
  Serial.println();
  mp3Serial.write(playFrame, FRAME_LEN);

  replyCount = 0;
  finishedSeen = false;
  finishedTrack = 0;
  timedOut = false;
  startedAt = millis();
  timeoutAt = startedAt + PLAY_TIMEOUT_MS;
  lastReport = startedAt;
}

void loop() {
  readReplies();
  const uint32_t now = millis();

  if (!finishedSeen && !timedOut && (int32_t)(now - timeoutAt) >= 0) timedOut = true;

  if (finishedSeen) {
    digitalWrite(STATUS_LED_PIN, ((now / 100) % 2) ? HIGH : LOW);  // fast blink: PASS
  } else if (timedOut) {
    // 3 short flashes (200 ms on/off each), then a pause of 800 ms: FAIL
    const uint32_t phase = (now - timeoutAt) % 2000;
    digitalWrite(STATUS_LED_PIN, (phase < 1200 && ((phase / 200) % 2) == 0) ? HIGH : LOW);
  } else {
    digitalWrite(STATUS_LED_PIN, ((now / 500) % 2) ? HIGH : LOW);  // slow blink: waiting
  }

  if ((uint32_t)(now - lastReport) >= REPORT_MS) {
    lastReport = now;
    report();
  }
}
