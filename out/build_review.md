# Build review: wiring-only variant (2026-11-30)

Run by the author of the change; no separate reviewer.

## Verified

| Check | Result |
|---|---|
| Schematic ERC | 0 errors, 0 warnings |
| Board DRC with schematic parity | 0 violations, 0 unconnected, 0 parity issues |
| `verify_firmware.py --export --pcb alien-simon-says.kicad_pcb` | 205 passed, 0 failed |
| `verify_build.py` (docs CSVs + PCB copper geometry) | 57 passed, 0 failed |
| `verify_build.py --selftest` (faults in copies) | 75/75 table faults, 2/2 body faults, 4/4 PCB faults caught |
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
