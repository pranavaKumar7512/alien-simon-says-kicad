# Per-step tests

One folder per build step (names as in `build-steps/`): a test sketch, a Wokwi scenario and
two generated diagrams, so each step can be simulated and then tested on the bench while
building. Every step has a sketch, scenario, README and the generated files. Current results, with what
is unproven for each step, are in [STATUS.md](STATUS.md): the wiring and KiCad pad-net checks pass
all 16 step/diagram combinations; steps 02 and 03 have changed since their previous simulations; steps 06-08 were not simulated.

- `diagram.json` ("upto"): build steps 1..N, the bench after step N.
- `diagram-alone.json` ("alone"): the power step plus step N only. Every step needs step 01
  (power) built first. Exception: step 08 alone also has play button 1 (SW1, D6, wired as in
  step 03), because its sketch waits for GO from that button.
- Build guide meter checks require only step 01 plus the step being checked; the guide also
  includes a whole-board check before Power.
- Both come from the `docs/` build tables through the same connectivity as `sim/gen_wokwi.py`
  (`python sim/gen_step_sims.py`), so a wrong table row changes the simulated circuit.

```sh
python sim/run_all_step_tests.py                       # everything: offline wiring check, then Wokwi per step
python sim/run_all_step_tests.py --wiring-only         # just the free offline check (all 8 steps)
python sim/run_step_test.py 03-buttons                 # compile, run both diagrams, PASS/FAIL
python sim/run_step_test.py 03-buttons --fault SW2:1   # remove a wire; the run must FAIL
python sim/check_step_wiring.py                        # offline connectivity for 8 steps, both diagrams
python sim/verify_step_kicad.py                        # compare both diagrams for all steps with KiCad pad nets
```

A step Wokwi cannot run because of the quota prints `SKIPPED: Wokwi quota`, never PASS.
Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` (never print it). The simulation
checks signal wiring only: it does not check +5V wiring, current or soldering (see each
step's README). The KiCad check skips unassigned holes and does not parse schematic wire
geometry or establish copper continuity, soldering or behaviour.

Safety rules for every step: USB and the 5 V supply are never connected together; strips,
servo and motor never run from USB; a step that needs the supply reports on D13 (and from
step 05 on the LCD), not the Serial Monitor. Passing a test is not approval to power up.

For USB upload on a populated bench with loads:

1. Unplug the 5 V supply and unplug USB.
2. Disconnect the 5V jumper and every peripheral signal jumper **at the Uno header**. The 5V jumper is on the Uno pin labelled **5V**, not analog pin A2 and not board hole A2, which is soldered.
3. Connect USB and upload, then unplug USB. The uploaded sketch starts running on USB, so keep the peripheral signals disconnected throughout.
4. With everything unpowered, refit the jumpers and check their labels. USB and the 5 V supply are never connected together.
