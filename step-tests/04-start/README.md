# Step 04 - Start button and its ring LED: bench test and simulation

**Prerequisite: build step 01 (power) first.** This test needs its Uno 5V and GND wires and the supply barrel jack (`build-steps/01-power`); both diagrams here include them, and `diagram-alone.json` is step 01 plus this step only.

Checks the Start button of build step 4 (`build-steps/04-start`): pressed once, it must pull
Uno pin A1 LOW, and the sketch must then drive the ring LED on A3 HIGH for 500 ms (the game's
timing, `START_LED_BLINK_MS`). Start is active LOW; the LED is active HIGH.

| Part | Uno pin | Notes |
|---|---|---|
| Start button signal (SW5 pin 1) | A1 | INPUT_PULLUP, pressed = LOW |
| Start button GND (SW5 pin 2) | GND_LOGIC | shared logic-GND |
| Start ring LED anode (SW5 pin 3) | A3 | active HIGH, no series resistor (see Safety) |

The step 03 buttons (D6, D7, D8, A0) are not tested again here.

## Files

- `step_04_start/step_04_start.ino` - the test sketch (pins from `alien-simon-says.ino`:
  `START_LED_PIN = A3`, with the same 500 ms lit time).
- `scenario.yaml` - Wokwi scenario: waits for `READY`, presses Start once, expects
  `PASS start START=1 LED=1`.
- `diagram.json` ("upto": steps 1-4) and `diagram-alone.json` ("alone": power step + step 4).
  Generated from `docs/` by `python sim/gen_step_sims.py`; do not edit.
- `wokwi.toml` - generated; reuses the project chips in `../../wokwi/chips`.

## Run in simulation

Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` in the environment. Each run uses
Wokwi CI minutes.

```sh
python sim/run_step_test.py 04-start                     # both diagrams, PASS/FAIL, exit code
python sim/run_step_test.py 04-start --fault SW5:1       # remove the Start signal wire: must FAIL
python sim/run_step_test.py 04-start --fault SW5:2       # remove the Start GND wire: must FAIL
python sim/run_step_test.py 04-start --fault A1:5        # remove the Uno +5V wire: PASS (see below)
python sim/run_step_test.py 04-start --fault A1:12       # remove the Uno A3 LED wire: PASS (see below)
```

Results (2026-12-01):

| Run | upto | alone |
|---|---|---|
| normal | PASS (`PASS start START=1 LED=1`) | PASS |
| `--fault SW5:1` (Start signal wire) | FAIL (timeout, `START=0`) | FAIL |
| `--fault SW5:2` (Start GND wire) | FAIL (timeout, `START=0`) | FAIL |
| `--fault A1:5` (Uno +5V wire) | **PASS** | **PASS** |
| `--fault A1:12` (Uno A3 wire to the LED) | **PASS** | **PASS** |

The two PASS rows are expected: the button and sketch use no +5V, and the sketch has no way
to see its own LED. A pass here does not prove the LED lights or that +5V is wired.

A person must observe the ring LED; the PASS only reports the commanded output.

## Run on the bench

The USB-only instructions immediately below apply to the step-only bench. On a populated bench with loads, use the isolation procedure below for upload, then run from the supply only after the applicable gates and meter checks.

This step needs **USB only. Never connect USB and the 5 V supply at the same time**; keep the
supply unplugged.

1. Supply unplugged, Uno USB connected, upload `step_04_start` (Arduino IDE or
   `arduino-cli compile/upload --fqbn arduino:avr:uno`).
2. Optional: open the Serial Monitor at 9600 baud. Expect `READY step_04_start`, then
   `STATE START=0 LED=0` repeating. Press Start once: the line becomes `STATE START=1 LED=1`,
   then `PASS start START=1 LED=1`, repeating.
3. Without the Serial Monitor, read D13 (on-board LED):
   - slow blink (500 ms on / 500 ms off): waiting for a press (the normal state before a press);
   - fast blink (100 ms on / 100 ms off): PASS;
   - three short flashes, then a pause: FAIL. The button was LOW at boot (`STUCK_START` on the
     Serial line). Fix the wire or let go of the button, then reset the board.
4. Look at the ring LED: it must light for about half a second on each press, then go dark
   again. A dark LED on a press points to the A3 wire, the LED, or its polarity.
5. From step 05 on, the same verdict is also shown on the LCD. There is no LCD in step 04.

On boot the sketch drives D5 and A2 low, clears the four strips and leaves the servo
unattached, D9 and D10 are never used. A populated bench requires the isolation procedure below.

For USB upload on a populated bench with loads:

1. Unplug the 5 V supply and unplug USB.
2. Disconnect the 5V jumper and every peripheral signal jumper **at the Uno header**. The 5V jumper is on the Uno pin labelled **5V**, not analog pin A2 and not board hole A2, which is soldered.
3. Connect USB and upload, then unplug USB. The uploaded sketch starts running on USB, so keep the peripheral signals disconnected throughout.
4. With everything unpowered, refit the jumpers and check their labels. USB and the 5 V supply are never connected together.


## Expected result

On USB with the supply disconnected: after one press of Start, the Serial line reads
`PASS start START=1 LED=1` and D13 blinks fast; the ring LED lit for about 0.5 s during the press.

## Safety

- Start LED: the firmware drives A3 straight to the LED with no series resistor, and its
  comment records that as a user-verified rating. Check that rating against the LED's
  datasheet or a meter before relying on it; do not add or remove a resistor on the strength
  of this README.
- Passing this test is not approval to power up. The README safety gates still apply: no
  fuse, meter +5 V against both grounds before connecting the supply, and the game
  repository's power gates.

## What the simulation does NOT prove

- Power wiring: the Uno +5V wire and the supply are not checked (the `A1:5` fault passes).
- The LED: the sketch cannot see its own LED, so the `A1:12` fault (A3 wire to the LED) passes.
  LED brightness, polarity, and whether the ring LED is wired to the common GND are bench checks.
- Contact quality, soldering, button bounce beyond the 25 ms debounce, and a real Start press
  (each test press is one simulated press of 200 ms).
- The LCD and sound: step 04 has neither in the test. The DFPlayer and the LCD are not part of
  this check.
