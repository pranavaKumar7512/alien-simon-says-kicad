# Step 06 - strips: bench test and simulation

**Prerequisite: build step 01 (power) first.** This test needs its Uno 5V and GND wires and the supply barrel jack (`build-steps/01-power`); both diagrams here include them, and `diagram-alone.json` is step 01 plus this step only.

Checks the four WS2812B strips of build step 6 (`build-steps/06-strips`): each strip is lit in
turn, red, green, blue, yellow, at LOW brightness, on the Uno pin the game firmware uses for it.

| Strip | Uno pin | Colour (game firmware) | Strip wires (docs/wires.csv) |
|---|---|---|---|
| red | D2 | 255, 0, 0 | STR1, 6 pixels |
| green | D12 | 0, 255, 0 | STR2 |
| blue | D4 | 0, 0, 255 | STR3 |
| yellow | D3 | 255, 140, 0 (amber) | STR4 |

The step 05 LCD shows the phase as a display only. The servo (step 07) and motor (step 08) are not used.

## Files

- `step_06_strips/step_06_strips.ino` - the test sketch. Brightness 24 of 255, one strip at a time,
  0.6 s lit per strip. D5 and A2 held LOW, strips cleared at boot, servo not attached.
- `scenario.yaml` - Wokwi scenario: waits for `READY`, then `STATE strip <name> lit` and
  `STATE strip <name> dark` for red, green, blue, yellow in that order, then
  `PASS strips R=1 G=1 B=1 Y=1`.
- `diagram.json` ("upto": steps 1-6) and `diagram-alone.json` ("alone": power step + step 6).
  Generated from `docs/` by `python sim/gen_step_sims.py`; do not edit.
- `wokwi.toml` - generated; reuses the project chips in `../../wokwi/chips`.

## Run in simulation

Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` in the environment. Each run uses
Wokwi CI minutes.

```sh
python sim/run_step_test.py 06-strips                     # compile, both diagrams, PASS/FAIL
python sim/run_step_test.py 06-strips --fault STR2:2      # remove green strip DIN wire: must FAIL
python sim/run_step_test.py 06-strips --fault A1:5        # remove the Uno +5V wire (power check)
```

Results (2026-12-01):

| Run | Result |
|---|---|
| compile (`arduino-cli`, uno) | PASS: program 6878 bytes (21 %), globals 535 bytes (26 %) |
| normal, `upto` and `alone` | not run: Wokwi returned "You have used up your Free plan monthly CI minute quota" |
| `--fault STR2:2` | not run (same quota) |
| `--fault A1:5` | not run (same quota) |

**The simulation has not yet been run for this step.** Until it passes on both diagrams, this
test is unverified. Re-run `python sim/run_step_test.py 06-strips --skip-compile` once the
Wokwi quota is restored.

What the sketch can show the simulator is the order of the four strip phases on the serial
line. It cannot see pixels, so a crossed or missing data wire to a strip is not expected to
change the serial output. That is why a strip-wire fault is not expected to make this test
FAIL, and the strip wiring must be judged with a screenshot or on the bench (see "What the
simulation does NOT prove").

## Run on the bench

**The strips need the external 5 V supply. They must never be run from USB.** On this board
the Uno 5V wire (`A2`) and the strip +5V (`A9`, `A19`, `A37`, `A47`) share strip row A. With that
wire in place, USB would power the strips, and an upload would back-feed that row. So use the
procedure below. USB and the 5 V supply must NEVER be connected at the same time.

1. Supply unplugged. USB unplugged.
2. Remove the Uno 5V wire from `A2` (the strips and LCD then have no power from USB).
3. Connect USB, upload `step_06_strips` (Arduino IDE, or
   `arduino-cli compile --fqbn arduino:avr:uno` and `arduino-cli upload`). Serial Monitor is optional.
4. Unplug USB.
5. Reseat the Uno 5V wire at `A2`.
6. Meter check before the supply touches the bench: measure the supply's output alone, +5 V
   against its GND. Then check the bench: no short between +5V and GND on row A and row C.
   Then follow the game repository's power gates (README in the game repo).
7. Connect the 5 V supply. Watch the Uno's D13 LED and the LCD row 1 (step 05 LCD, display only).

Expected result, with the supply connected:

| Time | D13 LED | LCD row 1 | Strip |
|---|---|---|---|
| 0 - 1 s | off | `WAIT` | all dark |
| 1 - 1.6 s | on (one pulse) | `RED` | red strip lit, the others dark |
| 2 - 2.6 s | on | `GREEN` | green strip lit |
| 3 - 3.6 s | on | `BLUE` | blue strip lit |
| 4 - 4.6 s | on | `YELLOW` | yellow (amber) strip lit |
| after 5 s | fast blink (100 ms on/off) | `PASS 4 STRIPS` | all dark |

Row 0 of the LCD reads `STEP 06 STRIPS`. The sketch stays on `PASS` until it is reset or
power is removed; it does not repeat the sequence.
Each strip's colour is judged by eye: the strip you light must match its label, and the
yellow strip must show amber, not white or green. The four strips must each light six pixels.
If an LCD is not fitted, the LCD rows stay blank and the D13 code is the only result.

Serial Monitor at 9600 baud (USB only, not during supply use): `READY step_06_strips`, then
`STATE strips wait`, then `STATE strip red lit` / `red dark`, and so on, then
`PASS strips R=1 G=1 B=1 Y=1` repeating.

What to check if the result is wrong:

- No `STATE strip green` line, or the wrong colour order on the serial line: a sketch or pin
  problem (compare with the table above).
- D13 on but a strip stays dark: check that strip's data wire (red D2, green D12, blue D4,
  yellow D3), its +5V and its GND. Check the supply first, then the strip wires.
- Two strips light at once: a data wire crossed to a neighbouring strip.

**Rerunning this sketch on a later bench:** once steps 7 and 8 are built, the servo and motor
also hang on row A (and step 8 uses the motor driver). The sketch never moves them, but the
supply procedure above still applies. Power the bench only after the later steps' gates.

## Safety

Passing this test is not approval to power up. The README safety gates still apply: no
fuse, meter +5 V against both grounds before connecting the supply, and the game
repository's power gates. Keep the brightness low; this sketch uses 24 of 255 on purpose.

## What the simulation does NOT prove

- **Power wiring is not checked.** The strips' +5V and GND (`A9`, `A19`, `A37`, `A47`, `C11`, `C21`,
  `C39`, `C49`) and the Uno 5V wire `A2` are not modelled as a load. A missing +5V wire is not
  expected to change the result (the same is true for step 03).
- **Strip data wires and colours are not checked.** The sketch cannot see the pixels. A
  wrong or missing DIN wire is not expected to change the serial output. Judge the colours and
  which strip lights with a screenshot or by eye.
- **The DFPlayer is a mock without audio.** It is in the `upto` diagram but this test does not use it.
- **Motor and driver drawings do not move.** Not used in this test.
- **Brightness and current are not modelled.** The simulated strip draws no current.
- **Soldering, cut quality and contact resistance are not checked.**
