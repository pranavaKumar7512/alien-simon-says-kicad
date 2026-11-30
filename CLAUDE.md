# alien-simon-says-ki-cad

KiCad 10 build plan: Alien Simon Says hand-wired on a 160 x 100 mm stripboard
(strips along 160 mm, user-confirmed 2026-11-30). Wiring-only design: the board
carries only wires, links, R1 and wire landing holes; DFPlayer and the four 2-leg
buttons are off board; no fuse and no capacitor (user decision 2026-11-30: do not
add them back). Read `README.md`. Git repo, branch `main`, PUBLIC on GitHub
(pranavaKumar7512/alien-simon-says-kicad): never commit secrets, `.env` or local paths.

## Map
- `scripts/design.py` - single source of truth, self-checking. Everything imports it.
- `gen_schematic.py` / `gen_pcb.py` + `gen_footprints.py` / `gen_3d.py` + `vrml_*.py` /
  `render.py` / `gen_docs.py` - generators. `verify_firmware.py`, `verify_build.py` -
  independent checks (must not import design.py).
- `gen_stripforge.py` - last step of `gen_pcb.py` (also runs alone): StripForge draws the
  full board's strips, holes and cut markers, then DRC. Needs the StripForge KiCad plugin
  installed (tested 0.3.0). `stripforge/` holds its generated `stripboard.toml`.
- `3d/stripboard_<step>.wrl` (step boards, old drawing method) belong to gen_pcb.py;
  the full board's strips come from the StripForge step. Other `3d/*.wrl` belong to gen_3d.py.
- `docs/` build guide + CSVs; `build-steps/` per-circuit boards; `sim/` Wokwi.
- `out/` reports and renders; `out/work-*` scratch.

## Rules
- Firmware in `../alien-simon-says` is the electrical truth. Never edit it from here.
- Do not hand-edit generated files. Commands are in README "Regenerate after changing the
  design".
- Never print `WOKWI_CLI_TOKEN`. No power-up approval exists.

## Lab notes - what not to do
- Don't design a board before asking the board's size AND copper pattern: a custom
  250 x 172 PCB was started, then thrown away.
- Don't use stock `Module:Arduino_UNO_R3` as a top-side shield pattern: mirrored.
- DFPlayer rows are 17.78 mm, not 15.24 mm (DFRobot dimension drawing).
- Netlist export drops `(on_board no)` symbols: export from a flipped copy.
- Don't say the grounds join only in the Uno: the MDD3A joins them too.
- Wokwi tests: `wait-serial` misses output printed during a preceding delay.
- Don't fix the board in KiCad or with StripForge's buttons: `gen_pcb.py` overwrites it.
  Change `design.py`. Plugin logs in `stripforge/` hold local paths: never commit them.
- Checks guarded by a part count (`if len(switches) == 4`) or indexing `cuts[0]`
  vanish or crash when parts leave the board: re-count checks after design changes.
