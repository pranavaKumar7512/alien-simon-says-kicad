# Step test status (2026-12-03)

Nothing here was tested on hardware, and no power-up approval exists. A passing test is not
approval to power up.

Every step 01-08 has a sketch and a standalone Wokwi diagram (`diagram-alone.json`): step 01
(power) plus that step. Step 08 alone also includes play button SW1 on D6, as wired in step 03,
because its sketch waits for GO from that button.

Two offline checks are available:

- **Wiring check** (`sim/check_step_wiring.py`): compares the committed diagrams with the build
  tables and firmware pins. All 16 step/diagram combinations pass. Removing SW1:1 on step 08
  fails both diagrams.
- **KiCad pad-net check** (`sim/verify_step_kicad.py`): compares each step diagram with KiCad
  PCB pad nets. All 16 step/diagram combinations pass; removing a wire fails the check. It
  compares mapped endpoints only where a KiCad pad net is assigned. Unassigned holes are
  skipped; schematic wire geometry and pin instances are not parsed as a netlist; copper
  continuity, soldering and behaviour are not established.

**Wokwi simulation** (`sim/run_step_test.py`) runs the step sketch against the same
diagrams. It models signals only: power wiring and ground are not modelled.
A Wokwi quota error is printed as `SKIPPED: Wokwi quota` and never counted as a pass.

Build guide meter checks can now be done with only step 01 plus the step being checked built.
The guide also has a whole-board check before the Power section.

| Step | Wiring check (offline) | KiCad PCB pad-net check | Wokwi simulation | Not proven |
|---|---|---|---|---|
| 01 power | PASS, both diagrams | PASS, both diagrams | PASS, both diagrams (2026-12-01); Uno +5V wire fault fails | Real voltage and current, the barrel jack, GND wires (a missing Uno GND wire is not detected), soldering |
| 02 sound | PASS, both diagrams | PASS, both diagrams | NOT re-simulated after sketch and scenario changes; previous PASS was for the old version | Audio (the DFPlayer is a mock), the SD card and file names, the 1 k value, +5V wiring (fault passes) |
| 03 buttons | PASS, both diagrams | PASS, both diagrams | NOT re-simulated after sketch and scenario changes; previous PASS was for the old version | +5V wiring (fault passes), switch bounce, soldering |
| 04 start | PASS, both diagrams | PASS, both diagrams | PASS, both diagrams (2026-12-01); Start signal or GND wire fault fails | The ring LED (the sketch cannot see it; an LED wire fault passes), LED polarity and current, +5V wiring |
| 05 lcd | PASS, both diagrams | PASS, both diagrams | PASS, both diagrams (2026-12-01); SDA or SCL wire fault fails | What the LCD shows (no screenshot), contrast, LCD power wiring (fault passes) |
| 06 strips | PASS, both diagrams | PASS, both diagrams | **Not run**: Wokwi free-plan CI minute quota used up. The sketch compiles | Everything the simulation would have shown. Pixels are not visible to the sketch even in the simulator, so strip colours and which strip lights need a bench check |
| 07 servo | PASS, both diagrams | PASS, both diagrams | **Not re-simulated** after sketch changes; previous version was not run due to quota | Everything the simulation would have shown, the real arm travel and linkage, the servo supply |
| 08 motor | PASS, both diagrams; SW1:1 fault fails both | PASS, both diagrams | **Not run**: same quota. The sketch compiles | Everything the simulation would have shown. The `expect-pin` checks in the scenario were never executed, so the scenario itself is unverified |

The current steps 02, 03 and 07 have **not been re-simulated** after changes; steps 06 and 08 are also **not simulation-tested**. Re-run `python sim/run_all_step_tests.py`
once the Wokwi quota is restored (each full run uses CI minutes, so run it once, not per step).

Every step's wiring is also unproven for: solder joints, cut tracks on the real board,
rail ratings, voltage drop and current. Steps 06 to 08 must not run from USB: follow the
"Run on the bench" procedure in each step's README.
