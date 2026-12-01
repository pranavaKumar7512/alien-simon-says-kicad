# Simulation of the stripboard wiring (Wokwi)

KiCad cannot run Arduino firmware (its simulator is analogue SPICE), so the
game runs in Wokwi on a circuit generated **only from the stripboard build
tables** in `../docs` (wires, links, part leads, and track cuts if any). The firmware is
the unchanged sketch from `../../alien-simon-says`.

## Results

**No scenario has been run on this design.** In this merged wiring-only design the
board carries only wires, three links, R1 and wire landing holes: the DFPlayer and
all buttons are off the board, and there is no fuse or capacitor. StripForge draws
the full board's strips; the simulation reads the build tables, not that drawing.

On 2026-11-30 `make_wokwi_project.py` rebuilt `../wokwi` and compiled it: 19 parts,
48 connections from the build tables, no device pin left unconnected. Its diagram
forms the same 24 electrical groups as that of the earlier design with modules
soldered on the board. The results below and the screenshots in `shots/` come from
that earlier design.

### Earlier design, 2026-11-30 (seed 0xFA4CB77D)

| Check | Result | What it proves about the wiring |
|---|---|---|
| `first-round` | PASS | Start, button 1, DFPlayer both directions, game logic |
| `button-remap` (4 rounds) | PASS (saved run re-checked with the corrected checker) | all four play buttons, colour remap |
| `servo-only-after-loss` | Ran to the end; checker FAIL: servo return 2999 ms, wants at least 3000 ms | loss sequence runs; a 1 ms timing assertion |
| LCD screenshot | shows `SCORE:0000000000` / `BEST:0000000000` | SDA, SCL, power |
| Strip screenshots | red, green, blue, yellow strips each lit in their own colour | D2, D12, D4, D3 reach the right strips |

**Not proven by simulation:** servo and motor wiring (their parts are visual
stand-ins; the game only logs what it commands; wiring is covered by
`../scripts/verify_build.py`), power, current, voltage drop, soldering, and your
actual modules.

## Corrections made to the test runner (simulation copy only)

The project's own breadboard circuit stops at the same step without them:
scenarios waited for messages that had already been printed, some firmware log
lines run together, and runs could end mid-line. See `gen_wokwi.py`.

## Run again

Needs `WOKWI_CLI_TOKEN` in the environment, `wokwi-cli` and `arduino-cli`.
Each run uses Wokwi CI minutes.

```sh
python sim/gen_wokwi.py
cd sim/run
python scripts/run-wokwi-tests.py --scenario first-round --no-persist
python scripts/run-wokwi-tests.py --scenario button-remap --no-persist
```

`gen_wokwi.py` deletes and rebuilds `sim/run/`.

## Per-step tests

`step-tests/NN-name/` holds a test sketch and scenario per build step, with two generated
diagrams (steps 1..N, and power step + step N). `python sim/run_step_test.py 03-buttons` runs
both; `--fault REF:PIN` removes a wire to prove the test can fail. Step 03 is done: it
passes on both diagrams and fails when a button signal or GND wire is removed, but still
passes with the +5V wire removed, so the simulation does not check power wiring there.
