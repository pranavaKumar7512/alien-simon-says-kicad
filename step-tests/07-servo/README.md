# Step 07 - servo: bench test and simulation

**Prerequisite: build step 01 (power) first.** This test needs its Uno 5V and GND wires and the supply barrel jack (`build-steps/01-power`); both diagrams here include them, and `diagram-alone.json` is step 01 plus this step only.

Checks the FS5106B servo of build step 7 (`build-steps/07-servo`): the signal from Uno D9
drives the arm within the game's physical travel, at the game's speed, and returns to rest.

| Item | Value (from the game firmware) |
|---|---|
| Signal | Uno D9 (Timer1 OC1A), 50 Hz, 16 MHz / 8 |
| Rest | 90 deg = 1500 us |
| Extend (Game Over) | 0 deg = 2300 us (`SERVO_REVERSED 1`) |
| Speed | full travel (700 to 2300 us) in `SERVO_TRAVEL_MS` 2500 ms, so 1500 to 2300 us takes about 1250 ms |
| Test motion | one out, 1000 ms hold, one back to rest, hold the final command for at least 100 ms, then detach |

Nothing is ever commanded outside 1500 to 2300 us. Timer1 is used only through the
register setup the game uses. No `analogWrite` on D9 or D10, no Servo library.

## Files

- `step_07_servo/step_07_servo.ino` - the test sketch.
- `scenario.yaml` - Wokwi scenario: waits for the warning state, the extend hold at 2300 us
  (`OCR1A=4600`) and the final `PASS servo phase=DONE pulse_us=1500 OCR1A=0`.
- `diagram.json` ("upto": steps 1-7) and `diagram-alone.json` ("alone": power step + step 7).
  Generated from `docs/` by `python sim/gen_step_sims.py`; do not edit.
- `wokwi.toml` - generated; reuses the project chips in `../../wokwi/chips`.

## Arming (the deliberate act)

Boot does not move the servo. The sketch does not attach the servo, does not touch D9, and
fast-blinks D13 for **10 s** as the warning. Only after that does it attach the servo, do one
slow out-and-back within the game's travel, and detach. The other steps' sketches never move the
servo; this step may move it only after this warning. A reset starts the warning again, and
disconnecting the supply cancels the test.

## Run in simulation

Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` in the environment. Each run uses
Wokwi CI minutes. The warning takes about 10 s, so one run is about 15 s.

```sh
python sim/run_step_test.py 07-servo                      # both diagrams, PASS/FAIL, exit code
python sim/run_step_test.py 07-servo --fault A1:24        # remove the D9 signal wire: must FAIL
python sim/run_step_test.py 07-servo --fault A1:5         # remove the Uno +5V wire (see below)
```

Historical results for the previous sketch (2026-12-01): compile PASS (arduino-cli, 13% flash, 12% RAM). Both Wokwi runs were
blocked: the Wokwi account's free-plan CI minute quota is used up, so `upto` and `alone`
have NOT been run. The fault runs have NOT been run either. The scenario is therefore
unproven until a run completes on a Wokwi account with minutes left.

## Run on the bench

The servo runs only from the external 5 V supply. **USB and the 5 V supply must never be
connected at the same time, and the servo is never powered from USB.** The Uno 5V wire at `A2`
is on the same strip row as the servo's +5V (`A54`), so USB would back-feed the servo.

For USB upload on a populated bench with loads:

1. Unplug the 5 V supply and unplug USB.
2. Disconnect the 5V jumper and every peripheral signal jumper **at the Uno header**. The 5V jumper is on the Uno pin labelled **5V**, not analog pin A2 and not board hole A2, which is soldered.
3. Connect USB and upload, then unplug USB. The uploaded sketch starts running on USB, so keep the peripheral signals disconnected throughout.
4. With everything unpowered, refit the jumpers and check their labels. USB and the 5 V supply are never connected together.

Before the first powered run, remove the servo horn and linkage. The initial shaft position is unknown and may move immediately when pulses begin. Meter the supply output alone for polarity and voltage, meter +5 V against both grounds, and follow the README and game repository power gates before connecting the supply. Keep clear during the 10 s warning and motion. After verifying unloaded motion, remove power before fitting or changing the horn or linkage; check full-travel clearance and ensure nothing is wired to the arm before any subsequent run.

Expected result on D13:
- Fast blink (100 ms on / 100 ms off) for 10 s: warning. A reset or disconnect cancels.
- Steady on while the arm moves out (about 1.25 s), then steady on during the 1 s hold.
- Steady on while the arm returns to rest (about 1.25 s).
- Fast blink again: done. The servo signal is detached after the final hold; physical rest must be observed.

Serial Monitor (9600 baud, optional, only during the USB upload step above, with the supply
unplugged): `READY step_07_servo`, then `STATE phase=...` lines, then
`PASS servo phase=DONE pulse_us=1500 OCR1A=0`. The Serial Monitor cannot be used while the
supply runs the servo.

LCD: this sketch never writes to the LCD. With step 07 alone (power step + servo) there is
no LCD; on a bench built through step 07 the LCD (step 05) is fitted but shows nothing from
this test. D13 (and the Serial Monitor during the USB step) is the only verdict.

Sound: this step has no sound output. The DFPlayer must stay silent; the sketch never sends
DFPlayer commands. Any sound from the bench means the wrong sketch is running.

A person must observe servo motion; PASS reports the commanded sequence, not physical movement.

Motion: the shaft must move smoothly out to the extend stop position and back to rest, without
stalling or buzzing. A stall or hum, or a move that reaches a mechanical stop, means stop
the supply and do not run again until the linkage is checked.

Rerunning on later benches: a bench built through step 8 has the motor and strips on the same
row. This sketch does not drive them, but the supply procedure above still applies to them.

**Passing this test is not approval to power up.** The README safety gates and the game
repository's power gates still apply, and the arm must be verified with a screenshot or by eye,
not by the simulation.

## Safety

- Never run the servo from USB; never connect USB and the supply at the same time.
- Remove the horn and linkage for the first powered run; check full-travel clearance and ensure nothing is wired to the arm before any subsequent run. The test moves the servo.
- Low bench limits: the sketch moves only within 1500 to 2300 us and detaches when done.
- Reset or disconnect cancels a run; a reset starts the 10 s warning again.

## What the simulation does NOT prove

- Power wiring is not checked: the Uno 5V wire (`A2`) and the servo +5V (`A54`) are not
  tested by the simulation. Use a meter on the bench.
- The Wokwi servo part is visual: the sim checks only that the sketch's own OCR1A register
  shows the commanded pulse (2 x `pulse_us`). It does not measure the D9 waveform or the arm
  position, and it does not prove the linkage clears the horn.
- The DFPlayer is a mock without audio: the sound check is not a test in this simulation.
- The motor and driver drawings do not move, and the strips are not part of this test.
- The arm's real travel and speed are not confirmed by these numbers; the real rig may need
  a smaller range than the game uses. A screenshot or a visual check is needed to judge the motion.
