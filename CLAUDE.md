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
  strips, holes and cut markers (if any) of the full board and every step board, fails if it
  adds a cut or link of its own, then DRCs the full board only. Needs the StripForge KiCad
  plugin installed (tested 0.3.0). `stripforge/` (root and in each step folder) holds its
  generated `stripboard.toml`.
- `3d/*.wrl` belong to gen_3d.py.
- `docs/` build guide + CSVs; `build-steps/` per-circuit boards; `sim/` Wokwi.
- `step-tests/NN-name/` per-step sketch + scenario + generated diagrams; `sim/wokwi_net.py` (shared
  connectivity), `sim/gen_step_sims.py`, `sim/run_step_test.py NN-name [--fault REF:PIN]`.
- `out/` reports and renders; `out/work-*` scratch.

## Rules
- Firmware in `../alien-simon-says` is the electrical truth. Never edit it from here.
- Do not hand-edit generated files. Commands are in README "Regenerate after changing the
  design".
- Never print `WOKWI_CLI_TOKEN`. No power-up approval exists.

## Lab notes - what not to do
- A step board needs a pin on both strips of each of its links, or StripForge calls the
  link "not needed": `gen_pcb.py` keeps the J1 pad soldered in an earlier step. Don't use
  `place_links = false` (empty link lists) or `[manual] links` (duplicate W refs).
- The plugin's "Run DRC" only sees a cut-free board through the copy
  `stripforge/<name>-stripforge.kicad_pcb` (`drc_copy`). Don't add a `.kicad_pro` there.
- With no track cuts the StripForge button treats a board as unbuilt: a CLI DRC pass does not prove the button works.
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
- The Wokwi free plan CI minute quota ran out after about 20 runs (2026-12-01), so steps 06-08 were never simulated. Batch runs with `python sim/run_all_step_tests.py` (it stops calling Wokwi after the first quota error) and check the quota before fanning out workers.

## Worker agents
- User decision 2026-12-03: Orca worker agents, both Claude and Codex, run in bypass permissions (`claude --dangerously-skip-permissions`, `codex --dangerously-bypass-approvals-and-sandbox`). This overrides the global "auto mode" default for this project. `worker-start` has no permission flag: use `orca terminal create --command "<agent cmd>"`, wait for tui-idle, then `worker-start --terminal <handle>`.
- User rule 2026-12-03: give every worker the best-suited model explicitly (Opus: reasoning/verification/review; Sonnet: coding and docs; Haiku: bulk mechanical; Codex: cross-checks). With bypass terminals pass it in the command (`--model <id>` for claude, `-m <id>` for codex).
- User rule 2026-12-03: pick the best-suited agent per worker task and always include Codex workers. Codex runs on the account whose `orca account list --json` workspaceLabel is "Personal (Plus)"; check the label, never guess.
- User rule 2026-12-03 (latest, overrides the mixed Claude/Codex lines above): use only Codex workers unless the user specifies otherwise; best Codex model per task, Plus account.
- The step procedures say to pull the Uno 5V wire at strip hole A2 before USB upload, but that end is soldered: the removable end is the Uno 5V header pin (and "A2" is also an Uno pin). Do not repeat the A2 instruction (audit 2026-12-03, ../audit-2026-12-03/).
