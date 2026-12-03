# Step 08 - motor: bench test and simulation

**Prerequisite: build step 01 (power) first.** This test needs its Uno 5V and GND wires and the supply barrel jack (`build-steps/01-power`); both diagrams here include them, and `diagram-alone.json` is step 01 plus this step only, plus play button 1 (SW1, D6) from step 03, which gives GO.

Checks the motor driver and motor of build step 8 (`build-steps/08-motor`): the MDD3A
driver's inputs M1A (Uno D5) and M1B (Uno A2), the motor outputs, and the stage order of the
game's motor gates, with bench limits (duty 20 %, short bursts).

Passing this test is not approval to power up.

## Files

- `step_08_motor/step_08_motor.ino` - the test sketch (six stages, see below).
- `scenario.yaml` - Wokwi scenario: goes through the six stages and checks the two driver
  inputs with `expect-pin` during the two wire taps.
- `diagram.json` ("upto": steps 1-8) and `diagram-alone.json` ("alone": power step + step 8,
  plus play button 1 (SW1) wired exactly as in step 03: Uno D6 to `Y2`, SW1 pin 1 to `Y11`,
  SW1 pin 2 to `AI12` on the logic ground row, so the sketch can get GO).
  Generated from `docs/` by `python sim/gen_step_sims.py`; do not edit.
- `wokwi.toml` - generated; reuses the project chips in `../../wokwi/chips`.

## The six stages

The sketch does nothing until GO. GO is the red play button (D6, from step 03) or a serial `g`
(the simulator). To run step 08 on its own (steps 01 and 08 only), fit play button 1 as in
step 03 first: Uno D6 wire to `Y2`, SW1 pin 1 to `Y11`, SW1 pin 2 to `AI12`. The other three
play buttons are not needed. Each stage prints its name on the LCD and, with the Serial Monitor, a
`WAIT_GO n=k` line.

| n | Stage | Motor | What happens |
|---|---|---|---|
| 1 | METER | disconnected | Both inputs LOW. Meter M1A and M1B to GND. |
| 2 | WIRE TAP | disconnected | D5 (M1A) HIGH for 300 ms, then A2 (M1B) HIGH for 300 ms. Each tap is a steady level. |
| 3 | BURST FWD | disconnected | Forward burst on D5: ramp to duty 51 of 255 (20 %), hold, ramp down, 500 ms. |
| 4 | BURST REV | disconnected | Reverse burst on A2: software PWM at the same duty, 500 ms. |
| 5 | UNLOADED | connected, no load | Forward burst, 500 ms. |
| 6 | LOADED | connected, with the load | Forward burst, 500 ms. |

Limits in the sketch: duty at most 51 of 255, every burst at most 1000 ms (the sketch's cap is
1000 ms and each burst is 500 ms), both inputs LOW after every stage, no `analogWrite` on D9 or
D10 (Timer1 belongs to the servo), no Servo library, the strips are cleared and never lit.

Stage 2's taps hold a full level for 300 ms each. This is the only full-level drive in the
test: it is a wiring check with the motor disconnected, not a drive. The game itself drives
forward only (`setMotorForward` in `alien-simon-says.ino`), so stage 4 reverse is a test-only
direction.

The sketch has no motion sensor. `PASS motor` means the six stages ran in order. It does not
show that the motor turned. Watch the motor, and meter the outputs.

## Run in simulation

Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` in the environment. Each run uses
Wokwi CI minutes.

```sh
python sim/run_step_test.py 08-motor                        # both diagrams, PASS/FAIL, exit code
python sim/run_step_test.py 08-motor --fault A1:11          # Uno A2 to M1B (X2): must FAIL
python sim/run_step_test.py 08-motor --fault A1:20          # Uno D5 to M1A (W2): must FAIL
python sim/run_step_test.py 08-motor --fault A1:5           # Uno 5V wire (+5V): record the result
```

Results:

- Compile (`arduino-cli compile --fqbn arduino:avr:uno`): **PASS**. 8902 of 32256 bytes of flash,
  538 of 2048 bytes of RAM.
- Wokwi runs: **not run yet; blocked.** `python sim/run_step_test.py 08-motor` printed
  `FAIL 08-motor [upto]` and `FAIL 08-motor [alone]`, both with
  `API Error: You have used up your Free plan monthly CI minute quota` (exit 1). This is the
  quota, not the test. The normal run and both `--fault` runs must be done again once the quota
  resets; only then do the PASS/FAIL results go here.

The scenario depends on two Wokwi features that have not yet been checked on this project:
`write-serial` (the GO signal in the simulator) and `expect-pin` on the MDD3A part pins `M1A`
and `M1B`. `expect-pin` works on `barrel-jack-breakout` in step 01, but nothing has confirmed it on
the MDD3A part. If the first simulator run fails on either step, the scenario is at fault, not
the wiring: fix the scenario and rerun.

Fault choice: `A1:11` cuts the Uno A2 wire to the driver's M1B. The M1B tap then reads LOW
(not HIGH), so `expect-pin` fails. `A1:20` does the same for M1A. The +5V fault is listed
to show what the simulation does not check.

## Run on the bench

**USB and the 5 V supply must NEVER be connected at the same time. The strips, servo and
motor never run from USB.** The Uno 5V wire goes to hole `A2` (the strip row, not Uno pin A2).
That row also feeds the strips, the servo, the driver and the motor. A USB upload with that
wire fitted would power them, so follow the order below exactly.

Before any power:

1. Supply unplugged. The motor (M2) is unplugged from the driver outputs (`MOTOR_OUT_A` and
   `MOTOR_OUT_B`, the two leads from U2 pins 6 and 7).
2. Check the driver wiring against `docs/BUILD_GUIDE.md` step 8. Secure the VB- wire (`C56`)
   and meter it to GND_LOAD: it must beep. A loose C56 sends motor current back through the
   thin logic ground and the Uno.
3. Meter +5V against both grounds. No steady beep.
4. Do not resolve the open decision in `docs/BUILD_GUIDE.md`: whether to keep the MDD3A signal-ground
   wire (U2 GND to hole `AI56`). The design wires it; this test does not change that.

Upload (USB only, supply disconnected):

5. Unplug the supply. Pull the Uno 5V wire from hole `A2`.
6. Connect USB. Upload `step_08_motor` (Arduino IDE, or `arduino-cli compile` and `upload`
   with `--fqbn arduino:avr:uno`). Disconnect USB.
7. Reseat the Uno 5V wire at hole `A2`.

Power and run:

8. Connect the supply (after the game's gates and the meter checks in the game README,
   "Motor gates"). Meter M1A and M1B against GND. With the Uno held in reset, both must read
   near 0 V. If either floats, stop: the game's README asks for 10 kΩ pull-downs, which this
   design does not have. Do not add parts without the coordinator's decision.
9. Stage 1 (METER): with the motor still disconnected, press reset and meter M1A and M1B against
   GND again. Both must read near 0 V.
10. Stage 2 (WIRE TAP): press the red play button. D13 stays on for each tap. During the first
    tap, M1A to GND must read close to the supply voltage; during the second, M1B to GND. A
    tap that reads 0 V points at a missing wire: stop and check that wire.
11. Stage 3 and stage 4 (bursts, motor still disconnected): press the play button for each.
    Meter MOTOR_OUT_A and MOTOR_OUT_B (U2 pins 6 and 7) against GND: the voltage rises and falls
    within about 0.5 s, peaking near 20 % of the supply. Forward and reverse must each appear once.
12. Connect the motor (M2) with nothing on the shaft. Stage 5 (UNLOADED): press the play button.
    The motor should turn briefly.
13. Attach the load you plan to use. Stage 6 (LOADED): press the play button. Watch the supply
    voltage and the motor; stop if the supply sags, the driver gets warm, or the load stalls.
14. Done: D13 blinks fast, and the LCD, if fitted, shows `PASS motor`. With the Serial Monitor (USB only, so
    not on the supply) the line reads `PASS motor stages=6 sequence_done motion_not_sensed`.

What to look at:

- **D13 (on-board LED):** slow blink (1 s) = waiting for GO; solid = a stage that drives or taps
  is running; fast blink (100 ms) = all stages done. The sketch has no FAIL code for the motor.
- **LCD (from step 05):** row 0 `STEP 08 MOTOR`, row 1 the stage (`1 METER` ... `6 LOADED`), then
  `PASS motor`. An absent LCD does not change the test result.
- **Sound:** none in this step. The DFPlayer is not part of this test.
- **Motion:** the motor turns in stages 5 and 6 only. A motor that does not turn while the meter
  shows a voltage on its leads points at the motor or its leads, not the sketch.

Expected result: stages 1 to 6 in order, M1A and M1B near 0 V at rest, a tap voltage on the
right input during its tap, bursts of about 500 ms at about 20 % supply, the motor turning in
stages 5 and 6, and `PASS motor` at the end.

Reboot: the sketch drives D5 and A2 LOW at boot and waits for GO, so a reset (or a rerun) does
not move the motor. It must still be run in this order.

## Safety

- Passing this test is not approval to power up. The README safety gates still apply: no fuse
  and no bulk capacitor in this build (see `docs/BUILD_GUIDE.md`), meter +5V against both grounds
  before every first connection, keep the supply where you can unplug it at once.
- Motor power: the FIT0458 is rated 3 to 7.5 V and draws up to 2.8 A stall. Never use a 9 V
  battery for it. VB+ (`A56`) comes from the supply only, never Uno USB, Vin or Uno 5V alone.
- Do not run the strips at full white with the motor until the current is measured. This test
  leaves the strips off.
- Follow every gate in `../../../alien-simon-says/README.md` (Power and physical limits, Motor gates).

## What the simulation does NOT prove

- **Power wiring is not checked.** The simulation models signal nets only. It cannot see the
  supply, the +5V or VB+ wires (`A56`, `A58`, `A2`) or the GND_LOAD and GND_LOGIC wires, nor
  current, voltage drop or heat. A pass says nothing about power.
- **The motor does not move in the simulation.** The `fit0458-motor-visual` chip is a
  drawing, with no torque, load or current. The MDD3A chip is a pass-through of M1A and M1B
  (`M1_OUT_A`/`M1_OUT_B`), with no current or duty. Stage 5 and 6 "turning" is not tested.
- **The DFPlayer is a mock without audio.** This step does not use sound.
- **The motor and driver drawings do not move** in the simulation. Only the expected pin levels are checked.
- **Strips and the servo cannot be judged by the simulation.** This step leaves the strips off and
  does not move the servo; a photo or screenshot is needed to judge those in later steps.
- Soldering, contact quality, the driver's real output stage and its brake behaviour, the
  motor's real current, and the MDD3A signal-ground decision (`AI56`) are not tested.
- Reverse (stage 4) is a test-only direction: the game drives forward only.
- The taps hold a full level for 300 ms with the motor disconnected. This is a wiring check; it
  is the only full-level output in the test.
