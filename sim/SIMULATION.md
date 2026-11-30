# Simulation of the stripboard wiring (Wokwi)

KiCad cannot run Arduino firmware (its simulator is analogue SPICE), so the
game runs in Wokwi on a circuit generated **only from the stripboard build
tables** in `../docs` (wires, links, part leads, and track cuts if any). The firmware is
the unchanged sketch from `../../alien-simon-says`.

## Results

**Not run on this wiring-only variant.** The project in `../wokwi` was rebuilt and
compiles, and its diagram has the same electrical connections as the one used for
the results below. Those results and the screenshots in `shots/` come from the
earlier design with modules soldered on the board (`main` branch).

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
