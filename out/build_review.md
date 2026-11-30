# Build review: stripboard version (worker "check", 2026-11-30)

## Verified

| Check | Result |
|---|---|
| `verify_firmware.py --export --pcb alien-simon-says.kicad_pcb` | 213 passed, 0 failed |
| `verify_build.py` (docs CSVs + PCB copper geometry) | 58 passed, 0 failed |
| `verify_build.py --selftest` (faults in copies) | 76/76 table faults, 1/1 body fault, 3/3 PCB faults caught |
| Meter claims in BUILD_GUIDE.md against the bare board (`out/work-check/check_guide.py`) | 186 checked, 0 wrong |

Results refer to the files as of 15:32 (PCB 15:31, BUILD_GUIDE 15:28). Re-run after any regeneration.

Not verified: anything physical (no hardware, no power); the two bus wires (in no CSV, though
BUILD_GUIDE lists them); the wire overlay and 3D models; ERC/DRC (their owners run those).
Body check (DFPlayer 20.32 square, 8 mm capacitor, 6 x 6 switches, 1k resistor): no used hole is
covered, no bodies overlap, no link crosses a body, used hole or other link.

## Problems

| # | Problem | Fix |
|---|---|---|
| 1 | BUILD_GUIDE step 2 says SPK1 (R9) and SPK2 (T9) must NOT beep, after telling the builder to wire the 8 ohm speaker across them. A continuity meter will beep, so a good board looks shorted. | Do the step 2 meter checks before connecting the speaker, or drop the SPK1/SPK2 pair and say it reads about 8 ohm. |
| 2 | BUILD_GUIDE step 2 says to plug in the DFPlayer, then lists "S30 and S32 must NOT beep". Pins 7 and 10 are both ground inside the module, so they will beep. | Do all meter checks with the DFPlayer unplugged. (Cut S31 has no electrical effect once the module is in; keeping it is harmless.) |
| 3 | GND_LOAD and GND_LOGIC also join inside the MDD3A (GND and VB- common), not only in the Uno as design.py, the notes and BUILD_GUIDE say. Part of the motor return can flow through the AI56 wire, strip AI and the Uno ground pins; if the C56 (VB-) wire opens, all of it does (stall 2.8 A). | Safest: omit the MDD3A signal-ground wire (U2 GND to AI56); VB- and the Uno C2 wire still give the reference. This departs from the README wiring, so decide first. Otherwise secure and meter the VB- wire before any motor test, and correct the "only inside the Uno" text. |
| 4 | C1 is at A51/C51 on the board, but the MDD3A is off board; README asks for the capacitor at the driver VB+/VB- (the guide also says it is "at the motor driver"). | Fit the capacitor at the MDD3A screw terminals (add one there, or move C1), with short leads. |
| 5 | No wire gauge is given. J10 carries the whole supply (fuse 3-5 A) and J9 up to 2.8 A through single 1.0 mm holes; thin jumper wire is unsuitable, and 18 AWG (1.02 mm) will not fit. | State about 20 AWG for F1-A58, PS1-C58, PS1-F1, A56/C56 to the MDD3A and the bus wires. |
| 6 | 6 x 6 tact switches usually have 6.5 x 4.5 mm leg spacing; the holes are 7.62 x 5.08 mm. The guide does not say the legs must be spread. | Add "gently spread the legs to fit 3 holes by 2 rows" and meter that the pair along each row is the permanently joined pair. |
| 7 | Bus wires are built in step 1 along rows A (A2-A59) and C (C2-C58). Their end holes also take leads (A2, C2, C58 in step 1; A59 in step 5), and later steps solder into holes under them (A9, A19, A24, A37, A47, A54, A56, C11, C21, C39, C49, C54, C56). A bus wire on a 1.9 mm strip is in the way. | Fit the bus wires last, after every row A and C lead is soldered and clipped; lay them along the strip over the joints, not through the end holes. |
| 8 | Row AI (logic ground, with the switch legs) and row AJ (+5V through W2) are adjacent strips; one solder bridge shorts the supply. | Meter AI to AJ after soldering the buttons and again after W2 and the LCD wires. |
