# Step 03 - buttons: bench test and simulation

**Prerequisite: build step 01 (power) first.** This test needs its Uno 5V and GND wires and the supply barrel jack (`build-steps/01-power`); both diagrams here include them, and `diagram-alone.json` is step 01 plus this step only.

Checks the four play buttons of build step 3 (`build-steps/03-buttons`): each button,
pressed once, must pull its own Uno pin LOW, and the right button must be on the right pin.

| Button | Uno pin | Letter |
|---|---|---|
| 1 red | D6 | R |
| 2 green | D7 | G |
| 3 blue | D8 | B |
| 4 yellow | A0 | Y |

Start (A1) and its LED (A3) belong to step 04.

## Files

- `step_03_buttons/step_03_buttons.ino` - the test sketch.
- `scenario.yaml` - Wokwi scenario: presses red, green, blue, yellow in turn and expects
  `STATE R=1 G=0 B=0 Y=0`, then `... G=1 ...`, and so on, ending in `PASS buttons R=1 G=1 B=1 Y=1`.
- `diagram.json` ("upto": steps 1-3) and `diagram-alone.json` ("alone": power step + step 3).
  Generated from `docs/` by `python sim/gen_step_sims.py`; do not edit.
- `wokwi.toml` - generated; reuses the project chips in `../../wokwi/chips`.

## Run in simulation

Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` in the environment. Each run uses
Wokwi CI minutes.

```sh
python sim/run_step_test.py 03-buttons                    # both diagrams, PASS/FAIL, exit code
python sim/run_step_test.py 03-buttons --fault SW2:1      # remove button 2's signal wire: must FAIL
python sim/run_step_test.py 03-buttons --fault A1:5       # remove the Uno +5V wire
```

Historical results for the previous sketch and scenario (2026-12-01; not validation of the updated version):

| Run | upto | alone |
|---|---|---|
| normal | PASS | PASS |
| `--fault SW2:1` (green signal wire) | FAIL (timeout waiting for `G=1`) | FAIL |
| `--fault SW3:2` (blue GND wire) | FAIL (timeout waiting for `B=1`) | FAIL |
| `--fault A1:5` (Uno +5V wire) | **PASS** | **PASS** |
| `--fault A1:5,PS1:1` (Uno and supply +5V wires) | **PASS** | **PASS** |

**The simulation does not check power wiring for this step.** The buttons use the Uno's
internal pull-ups and no simulated part needs the +5V net, so a missing +5V wire changes
nothing. A pass here says nothing about +5V; check +5V with a meter on the bench.

## Run on the bench

The USB-only instructions immediately below apply to the step-only bench. On a populated bench with loads, use the isolation procedure below for upload, then run from the supply only after the applicable gates and meter checks.

This step needs **USB only. Never connect USB and the 5 V supply at the same time**; keep the
supply unplugged.

1. Supply unplugged, Uno USB connected, upload `step_03_buttons` (Arduino IDE or
   `arduino-cli compile/upload --fqbn arduino:avr:uno`).
2. Open the Serial Monitor at 9600 baud (optional) and press red, green, blue, yellow in the prompted order, releasing each before the next. An unexpected press fails; reset to retry.
   Expect `STATE R=1 ...` filling in, then `PASS buttons R=1 G=1 B=1 Y=1`, repeating.
3. Without the Serial Monitor: the on-board LED (D13) lights while a button is held and
   blinks fast (100 ms on/off) after all four were seen.
4. `STUCK_R` etc. in the line means that pin was LOW at boot (signal wire shorted to GND or the
   button held): fix before trusting PASS.

On boot the sketch drives D5 and A2 low, clears the four strips and leaves the servo
unattached, D9 and D10 are never used. A populated bench requires the isolation procedure below.

For USB upload on a populated bench with loads:

1. Unplug the 5 V supply and unplug USB.
2. Disconnect the 5V jumper and every peripheral signal jumper **at the Uno header**. The 5V jumper is on the Uno pin labelled **5V**, not analog pin A2 and not board hole A2, which is soldered.
3. Connect USB and upload, then unplug USB. The uploaded sketch starts running on USB, so keep the peripheral signals disconnected throughout.
4. With everything unpowered, refit the jumpers and check their labels. USB and the 5 V supply are never connected together.


## Safety

Passing this test is not approval to power up. The README safety gates still apply: no
fuse, meter +5 V against both grounds before connecting the supply, and the game
repository's power gates.

## What it does not prove

Soldering, strip cuts you did not make, contact quality, bounce on real buttons beyond the
25 ms debounce, and any supply wiring (see above). Each button is pressed once.
