# Step test status (2026-12-01)

Nothing here was tested on hardware, and no power-up approval exists. A passing test is not
approval to power up.

Two kinds of check exist:

- **Wiring check** (`sim/check_step_wiring.py`): offline and free. Checks that the build tables,
  as turned into each step's two diagrams, join the right pins and nothing else. All 8 steps pass
  on both diagrams, and removing a wire makes them fail.
- **Wokwi simulation** (`sim/run_step_test.py`): runs the step's test sketch against the same
  diagrams. It models signals only: power wiring and ground are not modelled.

One command runs both: `python sim/run_all_step_tests.py` (`--wiring-only` for the free part).
A step whose simulation answers with the Wokwi quota error is printed as
`SKIPPED: Wokwi quota` and is never counted as a pass.

| Step | Wiring check (offline) | Wokwi simulation | Not proven |
|---|---|---|---|
| 01 power | PASS, both diagrams | PASS, both diagrams (2026-12-01); Uno +5V wire fault fails | Real voltage and current, the barrel jack, GND wires (a missing Uno GND wire is not detected), soldering |
| 02 sound | PASS, both diagrams | PASS, both diagrams (2026-12-01); DFPlayer RX wire fault fails | Audio (the DFPlayer is a mock), the SD card and file names, the 1 k value, +5V wiring (fault passes) |
| 03 buttons | PASS, both diagrams | PASS, both diagrams (2026-12-01); a signal or GND wire fault fails | +5V wiring (fault passes), switch bounce, soldering |
| 04 start | PASS, both diagrams | PASS, both diagrams (2026-12-01); Start signal or GND wire fault fails | The ring LED (the sketch cannot see it; an LED wire fault passes), LED polarity and current, +5V wiring |
| 05 lcd | PASS, both diagrams | PASS, both diagrams (2026-12-01); SDA or SCL wire fault fails | What the LCD shows (no screenshot), contrast, LCD power wiring (fault passes) |
| 06 strips | PASS, both diagrams | **Not run**: Wokwi free-plan CI minute quota used up. The sketch compiles | Everything the simulation would have shown. Pixels are not visible to the sketch even in the simulator, so strip colours and which strip lights need a bench check |
| 07 servo | PASS, both diagrams | **Not run**: same quota. The sketch compiles | Everything the simulation would have shown, the real arm travel and linkage, the servo supply |
| 08 motor | PASS, both diagrams | **Not run**: same quota. The sketch compiles | Everything the simulation would have shown. The `expect-pin` checks in the scenario were never executed, so the scenario itself is unverified |

Steps 06, 07 and 08 are **not simulation-tested**. Re-run `python sim/run_all_step_tests.py`
once the Wokwi quota is restored (each full run uses CI minutes, so run it once, not per step).

Every step's wiring is also unproven for: solder joints, cut tracks on the real board,
rail ratings, voltage drop and current. Steps 06 to 08 must not run from USB: follow the
"Run on the bench" procedure in each step's README.
