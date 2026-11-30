# Build review: merged wiring-only design (2026-11-30)

The board carries only wires, links, R1 and wire landing holes. The DFPlayer and
all buttons are off the board, and there is no fuse or capacitor. StripForge draws
the full board's strips. Automated checks only; no separate design review.

## Verified

| Check | Result |
|---|---|
| Schematic ERC (`out/erc.rpt`) | 0 errors, 0 warnings |
| Board DRC with schematic parity (`out/drc.rpt`) | 36 warnings, all `lib_footprint_issues` ("Holes" not found in library "StripForge"); 0 unconnected, 0 parity issues |
| StripForge DRC (`out/drc_stripforge.rpt`) | clean: 0 shorts, clearance, unconnected, parity, stripboard-rule or other errors; 36 expected stripboard-hole items filtered |
| StripForge drawing against `design.py` (merge run) | 0 cuts and 0 cut markers, as designed; 3 of 3 links on their holes |
| `verify_firmware.py --export --pcb alien-simon-says.kicad_pcb` | 205 passed, 0 failed |
| `verify_build.py` (docs CSVs + PCB copper geometry) | 57 passed, 0 failed |
| `verify_build.py --selftest` (faults in copies) | 75/75 table faults, 2/2 physical faults, 4/4 PCB faults caught |
| `sim/make_wokwi_project.py` | project compiles: 19 parts, 48 connections, no device pin left unconnected |
| `wokwi/diagram.json` against the earlier soldered-module design | same electrical groups (24) |

The build has no track cuts, so the two cut checks in `verify_build.py` pass with
nothing to test. The self-test covers cut handling by adding cuts that should not
be there.

Not verified: anything physical (no hardware, no power), the two bus wires (in no
CSV, though BUILD_GUIDE lists them), servo and motor movement, current, voltage
drop, and a Wokwi simulation run.

## Open points

| # | Point |
|---|---|
| 1 | No fuse and no bulk capacitor (owner's decision). A short circuit lets the supply push its full current through the wiring. The owner reports that their physical build ran well; not verified here. |
| 2 | The MDD3A joins both ground strips internally. If the `C56` wire comes loose, motor current returns through the Uno. Secure and meter it, or omit the wire at `AI56` (departs from the game's wiring: decide first). |
| 3 | Rows AI (logic ground) and AJ (+5 V) are neighbouring strips. Meter between them after the button and LCD wires. |
| 4 | Links W1 and W3 could both be dropped by landing the DFPlayer's +5 V wire at `A28` and its ground wire at `AI28`. They are kept so the DFPlayer wires land where its pins used to be and the link wiring does not change. |
