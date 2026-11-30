# Alien Simon Says - Stripboard Build

A complete, hand-solderable build of the **Alien Simon Says** memory game on a
160 x 100 mm stripboard, designed in **KiCad 10**: schematic, hole-accurate
board, 3D wiring views, step-by-step build guide, automated wiring checks and a
playable simulation.

![The complete game wired on stripboard, KiCad 3D view](docs/images/full-top.jpg)

**Contents:** [The game](#the-game) · [Hardware](#hardware) · [Build steps](#build-steps) ·
[View in KiCad](#view-it-in-kicad) · [StripForge](#stripforge) ·
[Simulate](#play-it-in-the-simulator) · [Verification](#verification) · [Safety](#safety)

> **Status:** design only. Nothing here has been built or measured on hardware,
> and nothing in this repository is approval to power a circuit.

## The game

Alien Simon Says is a memory game for one player. The game shows a growing
sequence of colours; you repeat it on four buttons. The twist: **the colours move
between the buttons** as you progress. Each light strip belongs to one button
position and shows the colour that button has right now.

1. **Press Start.** A countdown sound plays and the four strips show which colour
   each button currently has.
2. **Watch.** For each step of the sequence, the strip holding that colour lights
   up, with the colour's own sound.
3. **Repeat.** All four strips light in their current colours. Press the buttons
   for the colours you saw, in order. The pressed colour blinks off briefly.
4. **Level up.** Each round adds one step. After every third round a sound plays
   and the colours are **shuffled among the buttons**, so read the strips again.
5. **Lose.** A wrong button, or two buttons at once, ends the game: a servo moves,
   a motor spins up and a "play again" sound plays.

The LCD shows your current score and the best score, which the Uno remembers
after power-off. There is no fixed last round. The game code lives in the
[game repository](https://github.com/pranavaKumar7512/alien-simon-says-arduino).

## Hardware

| Part | Role |
|---|---|
| Arduino Uno R3 | Runs the game; sits beside the board |
| Stripboard 160 x 100 mm | All wiring; copper strips along the 160 mm side |
| 4 x WS2812B strips, 6 pixels each | One per button, left to right; each shows its button's current colour (wiring names them red, green, blue, yellow after the starting colours) |
| 4 x 6 mm tactile buttons | Play buttons |
| Ring-lit push button (3 wires) | Start |
| Grove 16x2 LCD (JHD1804M1) | Score and best score |
| DFPlayer Mini + 8 ohm speaker + 1 kOhm resistor | Sounds from an SD card |
| FS5106B servo | Moves when you lose |
| MAKER MDD3A driver + FIT0458 motor | Spins when you lose |
| 5 V supply, barrel breakout, 3-5 A inline fuse, 1000 uF capacitor | Power |
| 2 x 1x8 female headers, wire (about 20 AWG for power) | Assembly |

### Arduino connections

| Uno pin | Signal | Circuit |
|---|---|---|
| 5V | +5V | Power |
| GND | GND_LOAD | Power |
| D12 | NEO_GREEN | LED strips |
| D4 | NEO_BLUE | LED strips |
| D3 | NEO_YELLOW | LED strips |
| D2 | NEO_RED | LED strips |
| D11 | UNO_D11 | Sound |
| D10 | MP3_TX | Sound |
| D9 | SERVO_PWM | Servo |
| D5 | MOTOR_M1A | Motor |
| A2 | MOTOR_M1B | Motor |
| D6 | BTN1 | Play buttons |
| D7 | BTN2 | Play buttons |
| D8 | BTN3 | Play buttons |
| A0 | BTN4 | Play buttons |
| A1 | START_SW | Start button |
| A3 | START_LED | Start button |
| A4 | LCD_SDA | LCD |
| A5 | LCD_SCL | LCD |
| GND | GND_LOGIC | Power |

## Build steps

![The same board seen at an angle](docs/images/full-iso.jpg)

**Reading hole names:** with the component side up and the long edge horizontal,
columns **1-60** run left to right and rows **A-AJ** top to bottom, so `AI12` is
row AI, column 12. Every row is one copper strip.

Each picture shows **only that step's wires**; parts from earlier steps stay on
your board. The full instructions, with meter checks after every step, are in
**[docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md)**.

### Step 1 - Power

Bring in the 5 V supply through the inline fuse, fit the bulk capacitor and run the Uno's 5 V and two ground wires. Row **A** is the +5 V strip, row **C** the load ground, row **AI** the logic ground. The two heavy bus wires under rows A and C go on **last**, after every other lead on those rows.

<img src="docs/images/01-power-top.jpg" alt="Step 1, Power: top view" width="100%">

<details>
<summary>Holes, cuts, links and angled view</summary>

**Parts on the board**

| Part | What | Holes (pin: hole) |
|---|---|---|
| C1 | 1000uF/10V | 1: `A51`, 2: `C51` |

**Wires**

| From | Into hole | Colour |
|---|---|---|
| A1 5V | `A2` | red |
| F1 2 | `A58` | red |
| A1 GND | `C2` | black |
| PS1 GND | `C58` | light brown |
| A1 GND | `AI2` | black |

**Wires that do not touch the board**

| From | To | Colour |
|---|---|---|
| PS1 5V | F1 1 | red |

<img src="docs/images/01-power-iso.jpg" alt="Step 1, Power: angled view" width="100%">

KiCad file: [`build-steps/01-power/`](build-steps/01-power)

</details>

### Step 2 - Sound

Fit the two female header strips for the DFPlayer, **cut the eight strips between its pin rows**, then add the 1 kOhm resistor, three wire links and the speaker.

<img src="docs/images/02-sound-top.jpg" alt="Step 2, Sound: top view" width="100%">

<details>
<summary>Holes, cuts, links and angled view</summary>

**Parts on the board**

| Part | What | Holes (pin: hole) |
|---|---|---|
| U1 | DFPlayer Mini (MP3-TF-16P) | 1: `M28`, 2: `N28`, 3: `O28`, 4: `P28`, 5: `Q28`, 6: `R28`, 7: `S28`, 8: `T28`, 9: `T35`, 10: `S35`, 11: `R35`, 12: `Q35`, 13: `P35`, 14: `O35`, 15: `N35`, 16: `M35` |
| R1 | 1k | 1: `J22`, 2: `N22` |

**Cut the copper strip at:** `M31`, `N31`, `O31`, `P31`, `Q31`, `R31`, `S31`, `T31` (copper side: column numbers mirror when you flip the board)

**Wire links**

| Link | From | To | Colour |
|---|---|---|---|
| W1 | `A24` | `M24` | red |
| W3 | `S26` | `AI26` | black |

**Wires**

| From | Into hole | Colour |
|---|---|---|
| A1 D11 | `J2` | purple |
| A1 D10 | `O2` | blue |
| LS1 SPK1 | `R9` | grey |
| LS1 SPK2 | `T9` | grey |

<img src="docs/images/02-sound-iso.jpg" alt="Step 2, Sound: angled view" width="100%">

KiCad file: [`build-steps/02-sound/`](build-steps/02-sound)

</details>

### Step 3 - Play buttons

Fit the four play buttons, make three cuts to separate them, and link each button to its Uno wire row.

<img src="docs/images/03-buttons-top.jpg" alt="Step 3, Play buttons: top view" width="100%">

<details>
<summary>Holes, cuts, links and angled view</summary>

**Parts on the board**

| Part | What | Holes (pin: hole) |
|---|---|---|
| SW1 | BUTTON 1 | 1: `AG12 AG15`, 2: `AI12 AI15` |
| SW2 | BUTTON 2 | 1: `AG22 AG25`, 2: `AI22 AI25` |
| SW3 | BUTTON 3 | 1: `AG32 AG35`, 2: `AI32 AI35` |
| SW4 | BUTTON 4 | 1: `AG42 AG45`, 2: `AI42 AI45` |

**Cut the copper strip at:** `AG18`, `AG28`, `AG38` (copper side: column numbers mirror when you flip the board)

**Wire links**

| Link | From | To | Colour |
|---|---|---|---|
| W4 | `Y11` | `AG11` | blue |
| W5 | `Z21` | `AG21` | orange |
| W6 | `AA31` | `AG31` | grey |
| W7 | `AB41` | `AG41` | yellow |

**Wires**

| From | Into hole | Colour |
|---|---|---|
| A1 D6 | `Y2` | blue |
| A1 D7 | `Z2` | orange |
| A1 D8 | `AA2` | grey |
| A1 A0 | `AB2` | yellow |

<img src="docs/images/03-buttons-iso.jpg" alt="Step 3, Play buttons: angled view" width="100%">

KiCad file: [`build-steps/03-buttons/`](build-steps/03-buttons)

</details>

### Step 4 - Start button

Wire the ring-lit Start button: switch, shared common and ring light. No resistor on the light.

<img src="docs/images/04-start-top.jpg" alt="Step 4, Start button: top view" width="100%">

<details>
<summary>Holes, cuts, links and angled view</summary>

**Wires**

| From | Into hole | Colour |
|---|---|---|
| A1 A1 | `AC2` | yellow |
| SW5 SW | `AC50` | blue |
| A1 A3 | `AD2` | green |
| SW5 LED+ | `AD50` | green |
| SW5 COM | `AI50` | black |

<img src="docs/images/04-start-iso.jpg" alt="Step 4, Start button: angled view" width="100%">

KiCad file: [`build-steps/04-start/`](build-steps/04-start)

</details>

### Step 5 - LCD

Run the long +5 V link to the bottom row, then wire the LCD's power and I2C lines.

<img src="docs/images/05-lcd-top.jpg" alt="Step 5, LCD: top view" width="100%">

<details>
<summary>Holes, cuts, links and angled view</summary>

**Wire links**

| Link | From | To | Colour |
|---|---|---|---|
| W2 | `A59` | `AJ59` | red |

**Wires**

| From | Into hole | Colour |
|---|---|---|
| A1 A4 | `AE2` | white |
| DS1 SDA | `AE8` | white |
| A1 A5 | `AF2` | green |
| DS1 SCL | `AF9` | yellow |
| DS1 GND | `AI9` | black |
| DS1 VCC | `AJ8` | orange |

<img src="docs/images/05-lcd-iso.jpg" alt="Step 5, LCD: angled view" width="100%">

KiCad file: [`build-steps/05-lcd/`](build-steps/05-lcd)

</details>

### Step 6 - LED strips

Wire the four LED strips: power, ground and one data line each. The strips are not chained.

<img src="docs/images/06-strips-top.jpg" alt="Step 6, LED strips: top view" width="100%">

<details>
<summary>Holes, cuts, links and angled view</summary>

**Wires**

| From | Into hole | Colour |
|---|---|---|
| STR1 5V | `A9` | red |
| STR2 5V | `A19` | orange |
| STR3 5V | `A37` | orange |
| STR4 5V | `A47` | red |
| STR1 GND | `C11` | white |
| STR2 GND | `C21` | grey |
| STR3 GND | `C39` | brown |
| STR4 GND | `C49` | purple |
| A1 D12 | `E2` | yellow |
| STR2 DIN | `E20` | yellow |
| A1 D4 | `F2` | yellow |
| STR3 DIN | `F38` | yellow |
| A1 D3 | `G2` | yellow |
| STR4 DIN | `G48` | yellow |
| A1 D2 | `H2` | yellow |
| STR1 DIN | `H10` | yellow |

<img src="docs/images/06-strips-iso.jpg" alt="Step 6, LED strips: angled view" width="100%">

KiCad file: [`build-steps/06-strips/`](build-steps/06-strips)

</details>

### Step 7 - Servo

Plug in the servo: signal, +5 V and ground.

<img src="docs/images/07-servo-top.jpg" alt="Step 7, Servo: top view" width="100%">

<details>
<summary>Holes, cuts, links and angled view</summary>

**Wires**

| From | Into hole | Colour |
|---|---|---|
| M1 V+ | `A54` | orange |
| M1 GND | `C54` | black |
| A1 D9 | `V2` | yellow |
| M1 PWM | `V54` | yellow |

<img src="docs/images/07-servo-iso.jpg" alt="Step 7, Servo: angled view" width="100%">

KiCad file: [`build-steps/07-servo/`](build-steps/07-servo)

</details>

### Step 8 - Motor

Wire the motor driver, then connect the motor straight to the driver's output terminals.

<img src="docs/images/08-motor-top.jpg" alt="Step 8, Motor: top view" width="100%">

<details>
<summary>Holes, cuts, links and angled view</summary>

**Wires**

| From | Into hole | Colour |
|---|---|---|
| U2 VB+ | `A56` | orange |
| U2 VB- | `C56` | black |
| A1 D5 | `W2` | grey |
| U2 M1A | `W56` | grey |
| A1 A2 | `X2` | dark blue |
| U2 M1B | `X56` | dark blue |
| U2 GND | `AI56` | black |

**Wires that do not touch the board**

| From | To | Colour |
|---|---|---|
| U2 M1_OUT_A | M2 M+ | red |
| U2 M1_OUT_B | M2 M- | black |

<img src="docs/images/08-motor-iso.jpg" alt="Step 8, Motor: angled view" width="100%">

KiCad file: [`build-steps/08-motor/`](build-steps/08-motor)

</details>

### Copper side

Each track cut is a break in a copper strip at one hole; the build steps above list
the holes. The two thick wires reinforce the +5 V and load ground strips. Note that
column 1 is on the **right** from this side.

<img src="docs/images/underside.jpg" alt="Underside of the stripboard with track cuts and bus wires" width="100%">

## View it in KiCad

1. Open `alien-simon-says.kicad_pro`, then the **PCB Editor**.
2. Press **Alt+3** for the 3D viewer.
3. In the viewer's Appearance settings turn on **Use board stackup colors** so the
   board looks tan and the hole labels are readable.
4. To see the cut markers on the full board, show the **User.1** layer in the PCB
   Editor.
5. For one circuit at a time, open the boards in `build-steps/`.

The schematic is `alien-simon-says.kicad_sch`
([PDF](out/schematic.pdf)).

## StripForge

[StripForge](https://github.com/SomerledDesign/StripForge) is a KiCad plugin for
stripboard, still in beta (this project is tested with version 0.3.0). Here it draws
the **full board's** copper strips, holes and cut markers, using the 11 track cuts
and wire links W1-W7 of this design. The boards in `build-steps/` do not use
it; they are still drawn by this repository's own scripts.

You need the plugin to regenerate the board or to run StripForge's checks.

**Install**

1. In KiCad open **Preferences > Plugins** and tick **Enable KiCad API**.
2. Download both zip files from the
   [0.3.0 release](https://github.com/SomerledDesign/StripForge/releases/tag/v0.3.0).
3. In KiCad's **Plugin and Content Manager**, click **Install from File** and install
   `StripForge-libraries-0.3.0-pcm.zip`, then `StripForge-0.3.0-pcm.zip`.
4. Restart KiCad. The first time you open a board, the plugin may take a minute to set up.

**Run its design rule check (DRC)**

1. Open `alien-simon-says.kicad_pro` from the KiCad project manager, then the
   **PCB Editor**.
2. Click the **StripForge: Dialog** toolbar button, then **Run DRC**.
3. Read the report: there should be no shorts, clearance, unconnected or parity
   problems.

StripForge's rules (`alien-simon-says.kicad_dru`) relax the copper-to-edge
clearance to 0.1 mm for tracks and pads. On this board the copper at the outer
holes is still about 4 mm from the edge.

> **Regenerating overwrites your changes.** `scripts/gen_pcb.py` writes the board
> again from `scripts/design.py`. Edits made by hand in KiCad, or with StripForge's
> buttons (**Build strips**, **Add links**), are lost. For a lasting change, edit
> `scripts/design.py` and regenerate.

**What StripForge does not cover**

- It does not model the wires to the Arduino and the modules, or the thick bus wires
  on strips **A** and **C**.
- The 3D wires do not follow if you move parts.
- Solder from the **[build guide](docs/BUILD_GUIDE.md)**.

## Play it in the simulator

`wokwi/` runs the game code on the circuit generated from this stripboard's wiring.

```sh
git clone https://github.com/pranavaKumar7512/alien-simon-says-kicad alien-simon-says-ki-cad
git clone https://github.com/pranavaKumar7512/alien-simon-says-arduino alien-simon-says
cd alien-simon-says-ki-cad
python sim/make_wokwi_project.py   # needs arduino-cli and the game's libraries
```

Then open the `wokwi/` folder in VS Code, select `diagram.json` and run
**Wokwi: Start Simulator** ([details](wokwi/README.md)).

## Verification

Results from 2026-11-30:

| Check | Result |
|---|---|
| Schematic electrical rules | 0 errors, 0 warnings |
| KiCad board design rules, compared with the schematic (`out/drc.rpt`) | 36 warnings, all `lib_footprint_issues` ("Holes" not found in library "StripForge"); 0 unconnected, 0 parity. It was 0 warnings before StripForge |
| StripForge design rules (`out/drc_stripforge.rpt`) | clean: 0 shorts, 0 clearance, 0 unconnected, 0 parity; 36 expected stripboard-hole items filtered |
| Wiring against the firmware (`scripts/verify_firmware.py`) | 213 passed, 0 failed |
| Independent stripboard short/open check (`scripts/verify_build.py`) | 58 passed, 0 failed; self-test caught 76 of 76 table faults and 3 of 3 board faults |
| Board generator run twice (`scripts/gen_pcb.py`) | identical board file |
| Wokwi: first round, four-round reshuffle, LCD and strips | pass |
| Wokwi: loss sequence | runs; fails a 1 ms servo timing check |

Not covered: servo and motor movement, current, voltage drop, soldering and the
real parts. Details: [sim/SIMULATION.md](sim/SIMULATION.md).

## Repository layout

| Path | Contents |
|---|---|
| `alien-simon-says.kicad_*` | KiCad project, schematic and full board |
| `build-steps/` | One KiCad board per circuit |
| `docs/` | Build guide, wire/cut/link tables (CSV), pictures |
| `3d/`, `lib/` | 3D models, symbols and footprints |
| `scripts/` | Generators and checks; `design.py` is the single source of truth |
| `stripforge/` | StripForge settings (`stripboard.toml`, generated) and the plugin's own working files |
| `sim/`, `wokwi/` | Simulation generator and ready-to-run project |
| `out/` | Renders and check reports |

<details>
<summary>Regenerate after changing the design</summary>

`gen_pcb.py` needs the [StripForge](#stripforge) plugin: its last step runs
`gen_stripforge.py`, which draws the full board and checks it. To repeat only that
step, run `scripts/gen_stripforge.py` with KiCad's Python.

```sh
K="C:/Program Files/KiCad/10.0/bin"
"$K/python.exe" scripts/gen_schematic.py
"$K/python.exe" scripts/gen_3d.py
"$K/python.exe" scripts/gen_pcb.py
"$K/python.exe" scripts/render.py        # about 10 minutes
python scripts/gen_docs.py
"$K/python.exe" scripts/gen_readme.py
"$K/python.exe" scripts/verify_firmware.py --export --pcb alien-simon-says.kicad_pcb
"$K/python.exe" scripts/verify_build.py
```

Do not hand-edit generated files, including this README and the boards: the next
run overwrites them.
</details>

## Safety

- Check that your board's strips run along the 160 mm side, and that your
  DFPlayer's pin rows are 17.78 mm (7 holes) apart.
- Wire with everything unpowered. **Never connect Uno USB while the 5 V supply is connected.**
- Fit the 3-5 A fuse. Solder the capacitor across the motor driver's VB+ / VB-
  terminals (the board view shows holes `A51` / `C51`).
- **Open decision:** the motor driver joins both ground strips internally. If the
  `C56` ground wire comes loose, motor current returns through the Uno. Secure and
  meter it, or omit the driver's signal-ground wire at `AI56`.
- The code sets the speaker volume to the maximum; lower it before first tests.
- Follow the power limits and gates in the [game repository](https://github.com/pranavaKumar7512/alien-simon-says-arduino#safety-read-before-any-power).
