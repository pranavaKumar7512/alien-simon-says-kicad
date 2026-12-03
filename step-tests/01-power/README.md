# Step 01 - power: bench test and simulation

Checks the power route of build step 1 (`build-steps/01-power`): the Uno's 5 V and GND
pins and the 5 V barrel-jack supply wires reach the strip rows as the tables say.

**Simulation proves almost nothing for this step.** The wiring is power only, with no
signal wires. The simulator has no supply or voltage model, and the barrel-jack chip is a
visual marker only. The one check it can make (below) confirms that the tables connect the
jack's 5 V terminal to the Uno 5 V pin. The real checks are the meter checks on the bench.

## Wiring of this step (`docs/wires.csv`, step 1)

| From | Pin | To hole | Net | Colour |
|---|---|---|---|---|
| Uno R3 | 5V (pin 5) | A2 | +5V | red |
| 5 V barrel jack (PS1) | 1 (5V) | A58 | +5V | red |
| Uno R3 | GND (pin 7) | C2 | GND_LOAD | black |
| 5 V barrel jack (PS1) | 2 (GND) | C58 | GND_LOAD | tan |
| Uno R3 | GND (pin 6) | AI2 | GND_LOGIC | black |

Row A carries +5V, row C is the load ground and row AI the logic ground. No links (`W`) and no
parts belong to this step.

## Files

- `step_01_power/step_01_power.ino` - the test sketch: D13 blink plus Serial. It drives D5 and
  A2 LOW and clears the four strip pins at boot. It uses no D9/D10 and no servo.
- `scenario.yaml` - Wokwi scenario: waits for `READY step_01_power`, then for
  `PASS power uno_alive`, then checks that the simulated barrel-jack 5V terminal reads 1.
- `diagram.json` ("upto": steps 1 only) and `diagram-alone.json` ("alone": the same, since this is step 1).
  Generated from `docs/` by `python sim/gen_step_sims.py`; do not edit.
- `wokwi.toml` - generated; reuses the project chips in `../../wokwi/chips`.

## Run in simulation

Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` in the environment. Each run uses
Wokwi CI minutes.

```sh
python sim/run_step_test.py 01-power                      # both diagrams, PASS/FAIL, exit code
python sim/run_step_test.py 01-power --fault A1:5         # remove the Uno 5V wire: must FAIL
python sim/run_step_test.py 01-power --fault PS1:1        # remove the barrel-jack +5V wire: must FAIL
python sim/run_step_test.py 01-power --fault A1:6         # remove one Uno GND wire: passes (not detected)
```

Results (2026-12-01):

| Run | upto | alone |
|---|---|---|
| normal | PASS | PASS |
| `--fault A1:5` (Uno 5V wire) | FAIL (`Pin not found: 5V`) | FAIL |
| `--fault PS1:1` (barrel +5V wire) | FAIL (`Pin not found: 5V`) | not run |
| `--fault A1:6` (Uno GND wire, GND_LOGIC) | PASS | not run |
| `--fault PS1:2` (barrel GND wire) | not run | PASS |

The FAIL reason is the simulator losing the 5V terminal's net, not a measured voltage. The
expect-pin check does read values: a copy of the scenario with `value: 0` fails with
`expected to be 0 but was 1`. Missing GND wires are not detected, because nothing in the
simulation reads a ground net. Check every GND wire with the meter.

## Meter checks (power off, nothing plugged in) - the real proof

Do these before connecting anything to USB or the supply. Use a multimeter in continuity mode.

1. Continuity Uno GND header pin to hole C2 (GND_LOAD), and Uno GND to AI2 (GND_LOGIC).
2. Continuity Uno 5V pin to hole A2, and A2 to A58 on the same row (+5V).
3. Continuity barrel jack 5V terminal to A58, and barrel jack GND terminal to C58 (GND_LOAD).
4. No short: +5V row A against GND_LOAD row C and against GND_LOGIC row AI. Expect open
   (OL), not a beep or a low resistance. Repeat with the meter on both polarities.
5. A wrong pair (a beep between +5V and any ground, or no continuity on any line above) stops
   the test. Find the wire and fix it before going on.

## Run on the bench

The USB-only instructions immediately below apply to the step-only bench. On a populated bench with loads, use the isolation procedure below for upload, then run from the supply only after the applicable gates and meter checks.

This step needs **USB only, with the 5 V supply NOT connected**. USB and the 5 V supply must
NEVER be connected at once. Leave the barrel-jack wire unplugged from the supply.

1. Meter checks above passed. Supply unplugged, Uno connected over USB.
2. Compile and upload the sketch (Arduino IDE, or the CLI with the board's port):

   ```sh
   arduino-cli compile --fqbn arduino:avr:uno step-tests/01-power/step_01_power
   arduino-cli upload -p <PORT> --fqbn arduino:avr:uno step-tests/01-power/step_01_power
   ```

3. Expected result: D13 (on-board LED) blinks slowly (1 s on, 1 s off). This means the
   sketch is running. With the Serial Monitor at 9600 baud: `READY step_01_power`, then
   `PASS power uno_alive` repeating every 250 ms.
4. Powered check (USB only): meter DC volts, row A (+5V) to the Uno GND pin. Expect about
   4.7 to 5.1 V. Outside that range, unplug USB and find out why.
5. Nothing gets hot, smells or sparks. Unplug USB when done.

Nothing else is wired at this step, so nothing else should respond: no sound (step 02), no
buttons (03), no LCD (step 05 adds the LCD verdict, not this step) and no motion (steps 07-08).

For USB upload on a populated bench with loads:

1. Unplug the 5 V supply and unplug USB.
2. Disconnect the 5V jumper and every peripheral signal jumper **at the Uno header**. The 5V jumper is on the Uno pin labelled **5V**, not analog pin A2 and not board hole A2, which is soldered.
3. Connect USB and upload, then unplug USB. The uploaded sketch starts running on USB, so keep the peripheral signals disconnected throughout.
4. With everything unpowered, refit the jumpers and check their labels. USB and the 5 V supply are never connected together.


## Safety

Passing this test is **not approval to power up**. Before connecting the supply, meter +5 V
against both grounds, make sure there is no short, and follow the game repository's power gates
(`alien-simon-says` README). This test has no supply step: the supply is never connected for it.

## What the simulation does NOT prove

- Any real voltage, current, regulator or brownout behaviour (the simulator has no supply model).
- The barrel jack itself: the chip is a visual marker, and its 5V and GND terminals are not electrical.
- Ground wires: a missing GND wire passes (see the `A1:6` run).
- Solder joints, stripboard cuts, shorts between strips, and contact quality.
- The DFPlayer (mock, no audio), the motor and motor driver (drawings only, no motion), and the
  strips and servo (they need a screenshot or the bench to judge).
- Anything the later steps add.
