# Alien Simon Says - Stripboard Build

A **wiring-only** build of the **Alien Simon Says** memory game on a
160 x 100 mm stripboard, designed in **KiCad 10**: schematic, hole-accurate
board, 3D wiring views, step-by-step build guide, automated wiring checks and a
simulation project.

The board carries only wires, two bus wires, 3 wire links, one 1 kOhm resistor
and the holes where wires to the modules and switches are soldered.
No track is cut. Every module and switch stays off the board.

![The complete game wired on stripboard, KiCad 3D view](docs/images/full-top.jpg)

**Contents:** [The game](#the-game) · [Hardware](#hardware) · [Build steps](#build-steps) ·
[View in KiCad](#view-it-in-kicad) · [StripForge](#stripforge) ·
[Simulate](#play-it-in-the-simulator) · [Verification](#verification) · [Safety](#safety)

> **Status:** design only. The owner reports that their physical build ran well;
> that was not verified here. Nothing was measured on hardware for this design,
> and nothing in this repository is approval to power a circuit.
>
> **No fuse and no bulk capacitor:** both were removed at the owner's decision.
> Without a fuse, a short circuit lets the supply push its full current through
> the wiring.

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
| 4 x 2-leg momentary push buttons | Play buttons, off the board |
| Ring-lit push button (3 wires) | Start |
| Grove 16x2 LCD (JHD1804M1) | Score and best score |
| DFPlayer Mini (off the board) + 8 ohm speaker | Sounds from an SD card |
| 1 kOhm resistor | In the line to the DFPlayer's RX; the one part soldered on the board |
| FS5106B servo | Moves when you lose |
| MAKER MDD3A driver + FIT0458 motor | Spins when you lose |
| 5 V supply, barrel breakout | Power |
| Wire (about 20 AWG for power) | Assembly |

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

Each picture shows **only that step's wires**; wires from earlier steps stay on
your board. The full instructions, with meter checks after every step, are in
**[docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md)**.

### Step 1 - Power

Bring the barrel breakout's 5 V and ground wires to the board and run the Uno's 5 V and two ground wires. Row **A** is the +5 V strip, row **C** the load ground, row **AI** the logic ground. The two heavy bus wires under rows A and C go on **last**, after every other lead on those rows.

Test sketch: [`step_01_power`](step-tests/01-power/step_01_power/step_01_power.ino)

<img src="docs/images/01-power-top.jpg" alt="Step 1, Power: top view" width="100%">

<details>
<summary>Holes, links and angled view</summary>

**Wires**

| From | Into hole | Colour |
|---|---|---|
| A1 5V | `A2` | red |
| PS1 5V | `A58` | red |
| A1 GND | `C2` | black |
| PS1 GND | `C58` | light brown |
| A1 GND | `AI2` | black |

<img src="docs/images/01-power-iso.jpg" alt="Step 1, Power: angled view" width="100%">

KiCad file: [`build-steps/01-power/`](build-steps/01-power)

</details>

### Step 2 - Sound

Solder the 1 kOhm resistor and two wire links, then run four wires from the board to the DFPlayer beside it. Wire the speaker straight to the DFPlayer's two speaker pins.

Test sketch: [`step_02_sound`](step-tests/02-sound/step_02_sound/step_02_sound.ino)

<img src="docs/images/02-sound-top.jpg" alt="Step 2, Sound: top view" width="100%">

<details>
<summary>Holes, links and angled view</summary>

**Parts on the board**

| Part | What | Holes (pin: hole) |
|---|---|---|
| R1 | 1k | 1: `J22`, 2: `N22` |

**Wire links**

| Link | From | To | Colour |
|---|---|---|---|
| W1 | `A24` | `M24` | red |
| W3 | `S26` | `AI26` | black |

**Wires**

| From | Into hole | Colour |
|---|---|---|
| A1 D11 | `J2` | purple |
| U1 VCC | `M28` | red |
| U1 RX | `N28` | purple |
| A1 D10 | `O2` | blue |
| U1 TX | `O28` | blue |
| U1 GND | `S28` | black |

**Wires that do not touch the board**

| From | To | Colour |
|---|---|---|
| U1 SPK1 | LS1 SPK1 | grey |
| U1 SPK2 | LS1 SPK2 | grey |

<img src="docs/images/02-sound-iso.jpg" alt="Step 2, Sound: angled view" width="100%">

KiCad file: [`build-steps/02-sound/`](build-steps/02-sound)

</details>

### Step 3 - Play buttons

Run two wires to each of the four 2-leg push buttons: one signal, one ground. No resistors. The buttons stay off the board, left to right Button 1 to 4.

Test sketch: [`step_03_buttons`](step-tests/03-buttons/step_03_buttons/step_03_buttons.ino)

<img src="docs/images/03-buttons-top.jpg" alt="Step 3, Play buttons: top view" width="100%">

<details>
<summary>Holes, links and angled view</summary>

**Wires**

| From | Into hole | Colour |
|---|---|---|
| A1 D6 | `Y2` | blue |
| SW1 SIG | `Y11` | blue |
| A1 D7 | `Z2` | orange |
| SW2 SIG | `Z21` | orange |
| A1 D8 | `AA2` | grey |
| SW3 SIG | `AA31` | grey |
| A1 A0 | `AB2` | yellow |
| SW4 SIG | `AB41` | yellow |
| SW1 GND | `AI12` | black |
| SW2 GND | `AI22` | black |
| SW3 GND | `AI32` | black |
| SW4 GND | `AI42` | black |

<img src="docs/images/03-buttons-iso.jpg" alt="Step 3, Play buttons: angled view" width="100%">

KiCad file: [`build-steps/03-buttons/`](build-steps/03-buttons)

</details>

### Step 4 - Start button

Wire the ring-lit Start button: switch, shared common and ring light. No resistor on the light.

Test sketch: [`step_04_start`](step-tests/04-start/step_04_start/step_04_start.ino)

<img src="docs/images/04-start-top.jpg" alt="Step 4, Start button: top view" width="100%">

<details>
<summary>Holes, links and angled view</summary>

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

Test sketch: [`step_05_lcd`](step-tests/05-lcd/step_05_lcd/step_05_lcd.ino)

<img src="docs/images/05-lcd-top.jpg" alt="Step 5, LCD: top view" width="100%">

<details>
<summary>Holes, links and angled view</summary>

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

Test sketch: [`step_06_strips`](step-tests/06-strips/step_06_strips/step_06_strips.ino)

<img src="docs/images/06-strips-top.jpg" alt="Step 6, LED strips: top view" width="100%">

<details>
<summary>Holes, links and angled view</summary>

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

Wire the servo: signal, +5 V and ground.

Test sketch: [`step_07_servo`](step-tests/07-servo/step_07_servo/step_07_servo.ino)

<img src="docs/images/07-servo-top.jpg" alt="Step 7, Servo: top view" width="100%">

<details>
<summary>Holes, links and angled view</summary>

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

Test sketch: [`step_08_motor`](step-tests/08-motor/step_08_motor/step_08_motor.ino)

<img src="docs/images/08-motor-top.jpg" alt="Step 8, Motor: top view" width="100%">

<details>
<summary>Holes, links and angled view</summary>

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

No track cuts are needed. The two thick wires reinforce the +5 V and load
ground strips. Note that column 1 is on the **right** from this side.

<img src="docs/images/underside.jpg" alt="Underside of the stripboard with the bus wires" width="100%">

## Test each step

Every build step has a test sketch in [`step-tests/`](step-tests/README.md): upload it
after finishing that step, then compare with the expected result. One command runs the
offline wiring check for all 8 steps and then the simulation of each:

```sh
python sim/run_all_step_tests.py              # add --wiring-only for just the free offline check
```

The Wokwi simulation needs a Wokwi CI token and CI minutes. The free plan's monthly minutes ran out on 2026-12-01, so steps 6, 7 and 8 were never simulated: the command prints `SKIPPED: Wokwi quota` for a step it cannot run and never counts it as a pass. Their wiring is still checked offline (`--wiring-only`). Current results, step by step: [step-tests/STATUS.md](step-tests/STATUS.md).

| Step | Sketch to upload | How to run it | What to expect | Simulation |
|---|---|---|---|---|
| 1 power | `step_01_power` | USB only, supply unplugged | D13 (the Uno's on-board LED) blinks 1 s on, 1 s off. Meter row A against the Uno GND pin: about 4.7 to 5.1 V. | simulated, passes |
| 2 sound | `step_02_sound` | USB only, supply unplugged | Track 1 plays once, quietly. D13: slow blink = waiting, fast blink = PASS, three flashes then a pause = FAIL. | changed; not re-simulated |
| 3 buttons | `step_03_buttons` | USB only, supply unplugged | D13 lights while a button is held and blinks fast after all four buttons were pressed in prompted red, green, blue, yellow order. | changed; not re-simulated |
| 4 start | `step_04_start` | USB only, supply unplugged | D13 blinks slowly until Start is pressed. The ring light shows for about half a second per press, then D13 blinks fast (PASS). Three flashes = FAIL. | simulated, passes |
| 5 lcd | `step_05_lcd` | USB only, supply unplugged | The LCD shows `STEP 05 LCD TEST`, counts up, then `PASS COUNT 0020`. D13 blinks fast. | simulated, passes |
| 6 strips | `step_06_strips` | isolate Uno jumpers for USB upload, then run on the supply, never on USB (procedure below) | Each strip lights in turn at low brightness: red, green, blue, then yellow (amber). Then all are dark and D13 blinks fast. The colours are judged by eye. | compiles; NOT simulated (Wokwi quota used up) |
| 7 servo | `step_07_servo` | isolate Uno jumpers for USB upload, then run on the supply, never on USB (procedure below) | D13 blinks fast for 10 s (keep clear of the arm), then the arm makes one slow out-and-back move and D13 blinks fast again. Remove horn and linkage for the first powered run; observe motion. | changed; not re-simulated |
| 8 motor | `step_08_motor` | isolate Uno jumpers for USB upload, then run on the supply, never on USB (procedure below) | Use the default disconnected-output build for four button-triggered checks and bursts, then upload the connected-motor build and verify its one forward burst stage before connecting the motor. Observe motion and stopping; completion does not sense either. | compiles; NOT simulated (Wokwi quota used up) |

**Run safely.** USB and the 5 V supply are never connected together. With both unplugged,
disconnect the jumper at the Uno pin labelled 5V and every peripheral signal jumper at the
Uno header. The soldered board hole `A2` stays connected; analog A2 is a motor signal.
Connect USB and upload, then unplug USB. The sketch starts on USB, so keep signals disconnected.
With everything unpowered, refit the jumpers and check labels. Meter +5 V against both grounds
and follow the power gates before connecting the supply. Strips, servo and motor never run from
USB. The Serial Monitor cannot be used on the supply: read D13 and the LCD. Each step's README
has the details.

Nothing was tested on hardware. **Passing a test is not approval to power up.**

## View it in KiCad

1. Open `alien-simon-says.kicad_pro`, then the **PCB Editor**.
2. Press **Alt+3** for the 3D viewer.
3. In the viewer's Appearance settings turn on **Use board stackup colors** so the
   board looks tan and the hole labels are readable.
4. For one circuit at a time, open the boards in `build-steps/`.

The schematic is `alien-simon-says.kicad_sch`
([PDF](out/schematic.pdf)).

## StripForge

[StripForge](https://github.com/SomerledDesign/StripForge) is a KiCad plugin for
stripboard, still in beta (this project is tested with version 0.3.0). It builds the
**full board** and each of the **8 step boards** in `build-steps/` (copper strips and
holes, using wire links W1-W3 of this design). This design has no track cuts, and StripForge adds none.

You need the plugin to regenerate the boards or to run StripForge's checks.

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

**Step boards:** each board in `build-steps/` has the same **Run DRC** button. Each
build also saves a copy of that board in its folder's `stripforge/` subfolder, and the
button checks that copy. After you edit a board by hand, the button still checks the
last built copy, so run `scripts/gen_pcb.py` again (it overwrites hand edits). These
copies are not in git: after a fresh clone, run `scripts/gen_pcb.py` once before using
the button.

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
| KiCad board design rules, compared with the schematic (`out/drc.rpt`) | 36 warnings, all `lib_footprint_issues` ("Holes" not found in library "StripForge"); 0 unconnected, 0 parity |
| StripForge design rules (`out/drc_stripforge.rpt`) | clean: 0 shorts, 0 clearance, 0 unconnected, 0 parity; 36 expected stripboard-hole items filtered |
| Wiring against the firmware (`scripts/verify_firmware.py`) | 205 passed, 0 failed |
| Independent stripboard short/open check (`scripts/verify_build.py`) | 57 passed, 0 failed; self-test caught 75 of 75 table faults, 2 of 2 physical faults and 4 of 4 board faults |
| Board generator run twice (`scripts/gen_pcb.py`) | identical board file |
| Wokwi simulation of the whole design | no scenario run; the project compiles and has the same connections as the earlier soldered-module design |
| Per-step tests (`step-tests/`) | wiring check passes for all 8 steps; steps 1, 4 and 5 simulated and passed; changed steps 2, 3 and 7 were not re-simulated; steps 6 and 8 were not simulated (Wokwi quota used up). See [step-tests/STATUS.md](step-tests/STATUS.md) |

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
| `sim/`, `wokwi/` | Simulation generator, step test runner and ready-to-run project |
| `step-tests/` | A test sketch, scenario and simulation for every build step, and `STATUS.md` |
| `out/` | Renders and check reports |

<details>
<summary>Regenerate after changing the design</summary>

`gen_pcb.py` needs the [StripForge](#stripforge) plugin: its last step runs
`gen_stripforge.py`, which draws and checks the full board and the 8 step boards. To repeat only that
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

- Check that your board's strips run along the 160 mm side.
- Wire with everything unpowered. **Never connect Uno USB while the 5 V supply is connected.**
- **There is no fuse** (owner's decision, as is the missing bulk capacitor). A
  short circuit lets the supply push its full current through the wiring. Meter
  +5 V against both grounds before connecting the supply, and keep it where you
  can unplug it at once.
- **Open decision:** the motor driver joins both ground strips internally. If the
  `C56` ground wire comes loose, motor current returns through the Uno. Secure and
  meter it, or omit the driver's signal-ground wire at `AI56`.
- The code sets the speaker volume to the maximum; lower it before first tests.
- Follow the power limits and gates in the [game repository](https://github.com/pranavaKumar7512/alien-simon-says-arduino#safety-read-before-any-power).
