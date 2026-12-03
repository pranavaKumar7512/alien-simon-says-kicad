# Build guide - Alien Simon Says on the 160 x 100 mm stripboard

Rev 3.0, 2026-11-30. Generated from `scripts/design.py` by `scripts/gen_docs.py`. Do not edit by hand: change the design and regenerate.

**Nothing is powered while you wire.** Read the Power section at the end before you connect any supply. This guide is **not** power-up approval.

**Wiring only.** The board carries wires, wire links and R1. Every module and switch stays off the board and is joined to it by wires. There is no fuse and no bulk capacitor (see Power).

Totals: 61 module wires, 4 direct module-to-module wires, 3 links, 0 cuts, 2 bus wires, 2 on-board part pads.

## How to read the holes

- Put the board on the bench with the component side up. The 160 mm side runs left to right.
- Column 1 is at the **left** edge. Row **A** is at the **top**.
- A hole name is the row letters, then the column number. `AI12` is row AI, column 12. `A1` is the top-left hole.
- Each row is one copper strip that runs left to right on the underside. All the holes in one row are joined.
- Count from the top-left hole. The grid is 60 columns and rows A to AJ.
- The board may have a few spare holes past column 60 and past row AJ. Never count them. Columns are always counted from the edge that holds column 1.

## Cuts

This build needs **no track cuts**. Do not cut any strip.

## Tools and parts

| Ref | Part | Notes | Where |
|---|---|---|---|
| A1 | Arduino Uno R3 | Sits beside the board; 20 jumper wires to holes | off board, wire to the holes |
| U1 | DFPlayer Mini (MP3-TF-16P) | Beside the board: +5V, GND, RX, TX to the board; speaker on SPK1/SPK2 | off board, wire to the holes |
| R1 | 1k | Series resistor Uno D11 -> DFPlayer RX | on board, 2 holes |
| LS1 | 8ohm 0.5W speaker | - | off board, wire to the holes |
| PS1 | Barrel jack breakout 5V | - | off board, wire to the holes |
| SW5 | Ring-lit START | - | off board, wire to the holes |
| DS1 | Grove 16x2 LCD | - | off board, wire to the holes |
| M1 | FS5106B servo | - | off board, wire to the holes |
| U2 | MAKER MDD3A | - | off board, wire to the holes |
| M2 | FIT0458 motor | - | off board, wire to the holes |
| SW1 | BUTTON 1 | Off-board 2-leg momentary push button (INPUT_PULLUP: no resistor) | off board, wire to the holes |
| SW2 | BUTTON 2 | Off-board 2-leg momentary push button (INPUT_PULLUP: no resistor) | off board, wire to the holes |
| SW3 | BUTTON 3 | Off-board 2-leg momentary push button (INPUT_PULLUP: no resistor) | off board, wire to the holes |
| SW4 | BUTTON 4 | Off-board 2-leg momentary push button (INPUT_PULLUP: no resistor) | off board, wire to the holes |
| STR1 | RED 6px WS2812B (D2) | - | off board, wire to the holes |
| STR2 | GREEN 6px WS2812B (D12) | - | off board, wire to the holes |
| STR3 | BLUE 6px WS2812B (D4) | - | off board, wire to the holes |
| STR4 | YELLOW 6px WS2812B (D3) | - | off board, wire to the holes |

Wire landing groups J1 to J15 and wire links W1, W2, W3 are holes and wires, not parts.

Tools and extras:

- Soldering iron, solder, multimeter with a continuity beep.
- Insulated hook-up wire in the colours in the wire tables.
- Bus wire, about 20 AWG tinned, for the +5V and GND_LOAD strips (fit before step 6 testing).
- Prepared FAT32 microSD card with tracks 0001-0007 from the game repository `sdcard/card-mp3/`.
- Regulated, current-limited 5.0 V nominal supply and a USB cable for the Uno.
- Wire for heavy runs: about 20 AWG (18 AWG does not fit the 1.0 mm holes). Thinner hook-up wire is fine for signals.
- 4 x 2-leg momentary push buttons (play buttons), off the board.
- Wire strippers and side cutters.

## Step 1 - Power

5 V input, bus wires, Uno 5V and GND wires.

### Uno and bus wires

- Stand the Arduino Uno R3 beside the board, not on it. Its USB port must face up, as in `build-steps/01-power/`. Its pins are wired in each step below.
- The Uno's two GND pins are joined inside the Uno. GND_LOAD and GND_LOGIC are also joined inside the MDD3A (its signal GND is VB-). Once those wires are on, they beep through the Uno and the driver. That is expected.
- Before step 6 testing, fit all row A and C leads and the bus wires; see the bus-wire section.

### Off-board parts (wire them, do not solder them to the board)

- PS1: Barrel jack breakout 5V

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin 5V | A2 | +5V | red (#FF0000) | hook-up wire |
| PS1 pin 1 (5V) | A58 | +5V | red (#FF0000) | about 20 AWG |
| Uno pin GND | C2 | GND_LOAD | black (#000000) | hook-up wire |
| PS1 pin 2 (GND) | C58 | GND_LOAD | light brown (#C4A484) | about 20 AWG |
| Uno pin GND | AI2 | GND_LOGIC | black (#000000) | hook-up wire |

### Check with the multimeter before step 2

With all power off and modules and Uno disconnected, +5V and GND_LOAD must NOT beep. There is no fuse, so a short here puts the supply's full current into the wiring.

With all power off, disconnect module and Uno ends of wires for the isolated board continuity checks below. After restoring connections with power off, use resistance mode for +5V against both grounds; account for module paths and investigate persistent shorts or unexplained low resistance before applying power.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A58, A59
- **GND_LOAD**: C2, C58
- **GND_LOGIC**: AI2

Must NOT beep with modules and Uno disconnected; investigate any beep:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at AI2
- **GND_LOAD** at C2 must NOT beep with +5V at A2
- **GND_LOGIC** at AI2 must NOT beep with +5V at A2

### Test sketch for this step

- Sketch to upload: `step-tests/01-power/step_01_power/step_01_power.ino`
- Details and bench procedure: `step-tests/01-power/README.md`
- How to run it safely: With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout. For a bench populated with loads, refit only with power off, then use the verified supply for the test. On an isolated steps 1-5 bench with no high-load peripherals fitted, USB may be used alone for the test after checking the test README and applicable ratings.
- What to expect: D13 (the Uno's on-board LED) blinks 1 s on, 1 s off. Meter row A against the Uno GND pin: about 4.7 to 5.1 V.
- Simulation status: simulated, passes.
- Passing this test is **not** approval to power up.

### Look at

- KiCad step files: `build-steps/01-power/`
- Picture: `out/renders/01-power-top.png`

## Step 2 - Sound

1k resistor, two links, DFPlayer wires, speaker on the DFPlayer.

### Parts to solder on the board

| Ref | Part | Pin | Hole | Net |
|---|---|---|---|---|
| R1 | 1k | 1 | J22 | UNO_D11 |
| R1 | 1k | 2 | N22 | MP3_RX |


### Off-board parts (wire them, do not solder them to the board)

- LS1: 8ohm 0.5W speaker
- U1: DFPlayer Mini (MP3-TF-16P)

- The DFPlayer lies beside the board. First solder only the **board end** of its four wires and leave the DFPlayer ends free. The DFPlayer ends and the speaker come after the meter checks below.

### Links (insulated wire on the component side, soldered at both ends)

| Link | From | To | Net | Colour |
|---|---|---|---|---|
| W1 | A24 | M24 | +5V | red (#FF0000) |
| W3 | S26 | AI26 | GND_LOGIC | black (#000000) |

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin D11 | J2 | UNO_D11 | purple (#800080) | hook-up wire |
| U1 pin 1 (VCC) | M28 | +5V | red (#FF0000) | hook-up wire |
| U1 pin 2 (RX) | N28 | MP3_RX | purple (#800080) | hook-up wire |
| Uno pin D10 | O2 | MP3_TX | blue (#0000FF) | hook-up wire |
| U1 pin 3 (TX) | O28 | MP3_TX | blue (#0000FF) | hook-up wire |
| U1 pin 7 (GND) | S28 | GND_LOGIC | black (#000000) | hook-up wire |

### Check with the multimeter before step 3

Do these checks with the DFPlayer ends of its wires still **free** and the speaker not connected. A connected module can make a good board beep.

With all power off, disconnect module and Uno ends of wires for the isolated board continuity checks below. After restoring connections with power off, use resistance mode for +5V against both grounds; account for module paths and investigate persistent shorts or unexplained low resistance before applying power.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A24, A58, A59, M24, M28
- **GND_LOGIC**: S26, S28, AI2, AI26
- **MP3_RX**: N22, N28
- **MP3_TX**: O2, O28
- **UNO_D11**: J2, J22

Must NOT beep with modules and Uno disconnected; investigate any beep:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at S26; MP3_RX at N22; MP3_TX at O2; UNO_D11 at J2
- **GND_LOGIC** at S26 must NOT beep with +5V at A2; MP3_RX at N22; MP3_TX at O2; UNO_D11 at J2
- **MP3_RX** at N22 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; MP3_TX at O2; UNO_D11 at J2
- **MP3_TX** at O2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; UNO_D11 at J2
- **UNO_D11** at J2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26

### After the checks: DFPlayer and speaker

- Solder the free wire ends to the DFPlayer: VCC (pin 1), RX (pin 2), TX (pin 3), GND (pin 7). Its other pins stay unconnected, apart from the speaker below.
- Solder the speaker wires straight to the DFPlayer's speaker pins. They never touch the board.

| From | To | Net | Colour | Wire |
|---|---|---|---|---|
| U1 pin 6 (SPK1) | LS1 pin 1 (SPK1) | SPK1 | grey (#808080) | hook-up wire |
| U1 pin 8 (SPK2) | LS1 pin 2 (SPK2) | SPK2 | grey (#808080) | hook-up wire |

### Test sketch for this step

- Sketch to upload: `step-tests/02-sound/step_02_sound/step_02_sound.ino`
- Details and bench procedure: `step-tests/02-sound/README.md`
- How to run it safely: With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout. For a bench populated with loads, refit only with power off, then use the verified supply for the test. On an isolated steps 1-5 bench with no high-load peripherals fitted, USB may be used alone for the test after checking the test README and applicable ratings.
- What to expect: Track 1 plays once, quietly. D13: slow blink = waiting, fast blink = PASS, three flashes then a pause = FAIL.
- Simulation status: changed; not re-simulated.
- Passing this test is **not** approval to power up.

### Look at

- KiCad step files: `build-steps/02-sound/`
- Picture: `out/renders/02-sound-top.png`

## Step 3 - Play buttons

Two wires to each off-board button, Uno D6 D7 D8 A0.

### Off-board parts (wire them, do not solder them to the board)

- SW1: BUTTON 1
- SW2: BUTTON 2
- SW3: BUTTON 3
- SW4: BUTTON 4

- Each button has two legs: one wire to its signal hole, one to its ground hole. The legs are interchangeable. No resistor: the firmware uses `INPUT_PULLUP`.
- Left to right: Button 1 to Button 4.

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin D6 | Y2 | BTN1 | blue (#0000FF) | hook-up wire |
| SW1 pin 1 (SIG) | Y11 | BTN1 | blue (#0000FF) | hook-up wire |
| Uno pin D7 | Z2 | BTN2 | orange (#FFA500) | hook-up wire |
| SW2 pin 1 (SIG) | Z21 | BTN2 | orange (#FFA500) | hook-up wire |
| Uno pin D8 | AA2 | BTN3 | grey (#808080) | hook-up wire |
| SW3 pin 1 (SIG) | AA31 | BTN3 | grey (#808080) | hook-up wire |
| Uno pin A0 | AB2 | BTN4 | yellow (#FFFF00) | hook-up wire |
| SW4 pin 1 (SIG) | AB41 | BTN4 | yellow (#FFFF00) | hook-up wire |
| SW1 pin 2 (GND) | AI12 | GND_LOGIC | black (#000000) | hook-up wire |
| SW2 pin 2 (GND) | AI22 | GND_LOGIC | black (#000000) | hook-up wire |
| SW3 pin 2 (GND) | AI32 | GND_LOGIC | black (#000000) | hook-up wire |
| SW4 pin 2 (GND) | AI42 | GND_LOGIC | black (#000000) | hook-up wire |

### Check with the multimeter before step 4

With all power off, disconnect module and Uno ends of wires for the isolated board continuity checks below. After restoring connections with power off, use resistance mode for +5V against both grounds; account for module paths and investigate persistent shorts or unexplained low resistance before applying power.

Must beep together (same net, one piece of copper):
- **BTN1**: Y2, Y11
- **BTN2**: Z2, Z21
- **BTN3**: AA2, AA31
- **BTN4**: AB2, AB41
- **GND_LOGIC**: AI2, AI12, AI22, AI32, AI42

Must NOT beep with modules and Uno disconnected; investigate any beep:
- **BTN1** at Y2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; BTN2 at Z2; BTN3 at AA2; BTN4 at AB2
- **BTN2** at Z2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; BTN3 at AA2; BTN4 at AB2
- **BTN3** at AA2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; BTN4 at AB2
- **BTN4** at AB2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2
- **GND_LOGIC** at AI2 must NOT beep with +5V at A2

Press test, one button at a time (meter on the two holes of that button):
- SW1: press it. Y11 must beep with AI12 while held. Released, it must NOT beep.
- SW2: press it. Z21 must beep with AI22 while held. Released, it must NOT beep.
- SW3: press it. AA31 must beep with AI32 while held. Released, it must NOT beep.
- SW4: press it. AB41 must beep with AI42 while held. Released, it must NOT beep.

- Rows AI (logic ground) and AJ (+5V once step 5 is wired) are neighbour strips. Check the joints at AI12, AI22, AI32, AI42 for solder bridges: AI12 must NOT beep with AJ12. Meter again after the LCD step.

### Test sketch for this step

- Sketch to upload: `step-tests/03-buttons/step_03_buttons/step_03_buttons.ino`
- Details and bench procedure: `step-tests/03-buttons/README.md`
- How to run it safely: With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout. For a bench populated with loads, refit only with power off, then use the verified supply for the test. On an isolated steps 1-5 bench with no high-load peripherals fitted, USB may be used alone for the test after checking the test README and applicable ratings.
- What to expect: D13 lights while a button is held and blinks fast after all four buttons were pressed in prompted red, green, blue, yellow order.
- Simulation status: changed; not re-simulated.
- Passing this test is **not** approval to power up.

### Look at

- KiCad step files: `build-steps/03-buttons/`
- Picture: `out/renders/03-buttons-top.png`

## Step 4 - Start button

Ring-lit Start button, Uno A1 and A3.

### Off-board parts (wire them, do not solder them to the board)

- SW5: Ring-lit START

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin A1 | AC2 | START_SW | yellow (#FFFF00) | hook-up wire |
| SW5 pin 1 (SW) | AC50 | START_SW | blue (#0000FF) | hook-up wire |
| Uno pin A3 | AD2 | START_LED | green (#00FF00) | hook-up wire |
| SW5 pin 3 (LED+) | AD50 | START_LED | green (#00FF00) | hook-up wire |
| SW5 pin 2 (COM) | AI50 | GND_LOGIC | black (#000000) | hook-up wire |

### Check with the multimeter before step 5

With all power off, disconnect module and Uno ends of wires for the isolated board continuity checks below. After restoring connections with power off, use resistance mode for +5V against both grounds; account for module paths and investigate persistent shorts or unexplained low resistance before applying power.

Must beep together (same net, one piece of copper):
- **GND_LOGIC**: AI2, AI50
- **START_LED**: AD2, AD50
- **START_SW**: AC2, AC50

Must NOT beep with modules and Uno disconnected; investigate any beep:
- **GND_LOGIC** at AI2 must NOT beep with +5V at A2; START_LED at AD2; START_SW at AC2
- **START_LED** at AD2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; START_SW at AC2
- **START_SW** at AC2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2

### Test sketch for this step

- Sketch to upload: `step-tests/04-start/step_04_start/step_04_start.ino`
- Details and bench procedure: `step-tests/04-start/README.md`
- How to run it safely: With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout. For a bench populated with loads, refit only with power off, then use the verified supply for the test. On an isolated steps 1-5 bench with no high-load peripherals fitted, USB may be used alone for the test after checking the test README and applicable ratings.
- What to expect: D13 blinks slowly until Start is pressed. The ring light shows for about half a second per press, then D13 blinks fast (PASS). Three flashes = FAIL.
- Simulation status: simulated, passes.
- Passing this test is **not** approval to power up.

### Look at

- KiCad step files: `build-steps/04-start/`
- Picture: `out/renders/04-start-top.png`

## Step 5 - LCD

Grove LCD, +5 V lower strip link, Uno A4 A5.

### Off-board parts (wire them, do not solder them to the board)

- DS1: Grove 16x2 LCD

### Links (insulated wire on the component side, soldered at both ends)

| Link | From | To | Net | Colour |
|---|---|---|---|---|
| W2 | A59 | AJ59 | +5V | red (#FF0000) |

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin A4 | AE2 | LCD_SDA | white (#FFFFFF) | hook-up wire |
| DS1 pin 2 (SDA) | AE8 | LCD_SDA | white (#FFFFFF) | hook-up wire |
| Uno pin A5 | AF2 | LCD_SCL | green (#00FF00) | hook-up wire |
| DS1 pin 1 (SCL) | AF9 | LCD_SCL | yellow (#FFFF00) | hook-up wire |
| DS1 pin 4 (GND) | AI9 | GND_LOGIC | black (#000000) | hook-up wire |
| DS1 pin 3 (VCC) | AJ8 | +5V | orange (#FFA500) | hook-up wire |

### Check with the multimeter before step 6

With all power off, disconnect module and Uno ends of wires for the isolated board continuity checks below. After restoring connections with power off, use resistance mode for +5V against both grounds; account for module paths and investigate persistent shorts or unexplained low resistance before applying power.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A58, A59, AJ8, AJ59
- **GND_LOGIC**: AI2, AI9
- **LCD_SCL**: AF2, AF9
- **LCD_SDA**: AE2, AE8

Must NOT beep with modules and Uno disconnected; investigate any beep:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at AI2; LCD_SCL at AF2; LCD_SDA at AE2
- **GND_LOGIC** at AI2 must NOT beep with +5V at A2; LCD_SCL at AF2; LCD_SDA at AE2
- **LCD_SCL** at AF2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; LCD_SDA at AE2
- **LCD_SDA** at AE2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2

- AJ8 (+5V) must NOT beep with AI9 (logic ground). AI and AJ are neighbour strips. One solder bridge would short the supply.

### Test sketch for this step

- Sketch to upload: `step-tests/05-lcd/step_05_lcd/step_05_lcd.ino`
- Details and bench procedure: `step-tests/05-lcd/README.md`
- How to run it safely: With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout. For a bench populated with loads, refit only with power off, then use the verified supply for the test. On an isolated steps 1-5 bench with no high-load peripherals fitted, USB may be used alone for the test after checking the test README and applicable ratings.
- What to expect: The LCD shows `STEP 05 LCD TEST`, counts up, then `PASS COUNT 0020`. D13 blinks fast.
- Simulation status: simulated, passes.
- Passing this test is **not** approval to power up.

### Look at

- KiCad step files: `build-steps/05-lcd/`
- Picture: `out/renders/05-lcd-top.png`

## Step 6 - LED strips

Four 6-pixel strips, Uno D2 D12 D4 D3.

**Before this test:** with everything unpowered, fit all row A and C leads for the complete build and the bus wires as described in the bus-wire section. Before connecting U2 GND to AI56, fit and tug-test the VB- wire at the screw terminal and C56. Measure from the actual VB- screw terminal to the PS1 negative terminal through C58: require low resistance close to that of the shorted probes. This isolates the check from the alternate Uno ground path. A loose VB- lead sends motor current through the thin logic ground and Uno. Open owner decision before connecting AI56: whether to retain U2 signal GND to AI56. The design includes it and the game reference also connects driver logic GND; do not change wiring without the owner's decision. Complete the other step 6 wiring and checks first.

### Off-board parts (wire them, do not solder them to the board)

- STR1: RED 6px WS2812B (D2)
- STR2: GREEN 6px WS2812B (D12)
- STR3: BLUE 6px WS2812B (D4)
- STR4: YELLOW 6px WS2812B (D3)

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| STR1 pin 1 (5V) | A9 | +5V | red (#FF0000) | hook-up wire |
| STR2 pin 1 (5V) | A19 | +5V | orange (#FFA500) | hook-up wire |
| STR3 pin 1 (5V) | A37 | +5V | orange (#FFA500) | hook-up wire |
| STR4 pin 1 (5V) | A47 | +5V | red (#FF0000) | hook-up wire |
| STR1 pin 3 (GND) | C11 | GND_LOAD | white (#FFFFFF) | hook-up wire |
| STR2 pin 3 (GND) | C21 | GND_LOAD | grey (#808080) | hook-up wire |
| STR3 pin 3 (GND) | C39 | GND_LOAD | brown (#A52A2A) | hook-up wire |
| STR4 pin 3 (GND) | C49 | GND_LOAD | purple (#800080) | hook-up wire |
| Uno pin D12 | E2 | NEO_GREEN | yellow (#FFFF00) | hook-up wire |
| STR2 pin 2 (DIN) | E20 | NEO_GREEN | yellow (#FFFF00) | hook-up wire |
| Uno pin D4 | F2 | NEO_BLUE | yellow (#FFFF00) | hook-up wire |
| STR3 pin 2 (DIN) | F38 | NEO_BLUE | yellow (#FFFF00) | hook-up wire |
| Uno pin D3 | G2 | NEO_YELLOW | yellow (#FFFF00) | hook-up wire |
| STR4 pin 2 (DIN) | G48 | NEO_YELLOW | yellow (#FFFF00) | hook-up wire |
| Uno pin D2 | H2 | NEO_RED | yellow (#FFFF00) | hook-up wire |
| STR1 pin 2 (DIN) | H10 | NEO_RED | yellow (#FFFF00) | hook-up wire |

### Check with the multimeter before step 7

With all power off, disconnect module and Uno ends of wires for the isolated board continuity checks below. After restoring connections with power off, use resistance mode for +5V against both grounds; account for module paths and investigate persistent shorts or unexplained low resistance before applying power.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A9, A19, A37, A47, A58, A59
- **GND_LOAD**: C2, C11, C21, C39, C49, C58
- **NEO_BLUE**: F2, F38
- **NEO_GREEN**: E2, E20
- **NEO_RED**: H2, H10
- **NEO_YELLOW**: G2, G48

Must NOT beep with modules and Uno disconnected; investigate any beep:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at AI2; NEO_BLUE at F2; NEO_GREEN at E2; NEO_RED at H2; NEO_YELLOW at G2
- **GND_LOAD** at C2 must NOT beep with +5V at A2; NEO_BLUE at F2; NEO_GREEN at E2; NEO_RED at H2; NEO_YELLOW at G2
- **NEO_BLUE** at F2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; NEO_GREEN at E2; NEO_RED at H2; NEO_YELLOW at G2
- **NEO_GREEN** at E2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; NEO_RED at H2; NEO_YELLOW at G2
- **NEO_RED** at H2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; NEO_YELLOW at G2
- **NEO_YELLOW** at G2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2

### Test sketch for this step

- Sketch to upload: `step-tests/06-strips/step_06_strips/step_06_strips.ino`
- Details and bench procedure: `step-tests/06-strips/README.md`
- How to run it safely: With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout. Strips, servo and motor never run from USB. The Serial Monitor cannot be used while the supply is connected.
- What to expect: Each strip lights in turn at low brightness: red, green, blue, then yellow (amber). Then all are dark and D13 blinks fast. The colours are judged by eye.
- Simulation status: compiles; NOT simulated (Wokwi quota used up).
- Passing this test is **not** approval to power up.

### Look at

- KiCad step files: `build-steps/06-strips/`
- Picture: `out/renders/06-strips-top.png`

## Step 7 - Servo

FS5106B servo, Uno D9.

### Off-board parts (wire them, do not solder them to the board)

- M1: FS5106B servo

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| M1 pin 2 (V+) | A54 | +5V | orange (#FFA500) | hook-up wire |
| M1 pin 3 (GND) | C54 | GND_LOAD | black (#000000) | hook-up wire |
| Uno pin D9 | V2 | SERVO_PWM | yellow (#FFFF00) | hook-up wire |
| M1 pin 1 (PWM) | V54 | SERVO_PWM | yellow (#FFFF00) | hook-up wire |

### Check with the multimeter before step 8

With all power off, disconnect module and Uno ends of wires for the isolated board continuity checks below. After restoring connections with power off, use resistance mode for +5V against both grounds; account for module paths and investigate persistent shorts or unexplained low resistance before applying power.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A54, A58, A59
- **GND_LOAD**: C2, C54, C58
- **SERVO_PWM**: V2, V54

Must NOT beep with modules and Uno disconnected; investigate any beep:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at AI2; SERVO_PWM at V2
- **GND_LOAD** at C2 must NOT beep with +5V at A2; SERVO_PWM at V2
- **SERVO_PWM** at V2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2

### Test sketch for this step

- Sketch to upload: `step-tests/07-servo/step_07_servo/step_07_servo.ino`
- Details and bench procedure: `step-tests/07-servo/README.md`
- How to run it safely: With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout. Strips, servo and motor never run from USB. The Serial Monitor cannot be used while the supply is connected.
- What to expect: D13 blinks fast for 10 s (keep clear of the arm), then the arm makes one slow out-and-back move and D13 blinks fast again. Remove horn and linkage for the first powered run; observe motion.
- Simulation status: changed; not re-simulated.
- Passing this test is **not** approval to power up.

### Look at

- KiCad step files: `build-steps/07-servo/`
- Picture: `out/renders/07-servo-top.png`

## Step 8 - Motor

MDD3A driver and FIT0458 motor, Uno D5 A2.

**Prerequisite:** fit SW1 (the red play button) and its D6 and ground wiring from step 3; it provides GO when running on the supply.
**Open owner decision before step 8:** whether to retain U2 signal GND to AI56. This design includes it, and the game reference also connects driver logic GND. Do not change the wiring without the owner's decision. Before connecting AI56, fit and tug-test VB- at the screw terminal and C56 with power off, then check resistance from the actual VB- screw terminal to the PS1 negative terminal through C58: require low resistance close to that of the shorted probes. The alternate Uno ground path must be disconnected for this check.
Identify M1A and M1B on the MDD3A control input header, distinct from the similarly labelled motor output screw terminals. The 5V0 control-header pin is an output; do not feed it. Insulate each of the motor's four encoder leads.

### Off-board parts (wire them, do not solder them to the board)

- M2: FIT0458 motor
- U2: MAKER MDD3A

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| U2 pin 4 (VB+) | A56 | +5V | orange (#FFA500) | about 20 AWG |
| U2 pin 5 (VB-) | C56 | GND_LOAD | black (#000000) | about 20 AWG |
| Uno pin D5 | W2 | MOTOR_M1A | grey (#808080) | hook-up wire |
| U2 pin 2 (M1A) | W56 | MOTOR_M1A | grey (#808080) | hook-up wire |
| Uno pin A2 | X2 | MOTOR_M1B | dark blue (#00008B) | hook-up wire |
| U2 pin 3 (M1B) | X56 | MOTOR_M1B | dark blue (#00008B) | hook-up wire |
| U2 pin 1 (GND) | AI56 | GND_LOGIC | black (#000000) | hook-up wire |

| From | To | Net | Colour | Wire |
|---|---|---|---|---|
| U2 pin 6 | M2 pin 1 | MOTOR_OUT_A | red (#FF0000) | about 20 AWG |
| U2 pin 7 | M2 pin 2 | MOTOR_OUT_B | black (#000000) | about 20 AWG |

### Check with the multimeter before the Power section

With all power off, disconnect module and Uno ends of wires for the isolated board continuity checks below. After restoring connections with power off, use resistance mode for +5V against both grounds; account for module paths and investigate persistent shorts or unexplained low resistance before applying power.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A56, A58, A59
- **GND_LOAD**: C2, C56, C58
- **GND_LOGIC**: AI2, AI56
- **MOTOR_M1A**: W2, W56
- **MOTOR_M1B**: X2, X56

Must NOT beep with modules and Uno disconnected; investigate any beep:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at AI2; MOTOR_M1A at W2; MOTOR_M1B at X2
- **GND_LOAD** at C2 must NOT beep with +5V at A2; MOTOR_M1A at W2; MOTOR_M1B at X2
- **GND_LOGIC** at AI2 must NOT beep with +5V at A2; MOTOR_M1A at W2; MOTOR_M1B at X2
- **MOTOR_M1A** at W2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2; MOTOR_M1B at X2
- **MOTOR_M1B** at X2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at AI2

### Test sketch for this step

- Sketch to upload: `step-tests/08-motor/step_08_motor/step_08_motor.ino`
- Details and bench procedure: `step-tests/08-motor/README.md`
- How to run it safely: With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout. Strips, servo and motor never run from USB. The Serial Monitor cannot be used while the supply is connected.
- What to expect: follow the disconnected-output and connected-motor modes in `step-tests/08-motor/README.md`; observe the output and motor yourself, because a completion indication cannot sense motion.
- Simulation status: compiles; NOT simulated (Wokwi quota used up).
- Passing this test is **not** approval to power up.

### Look at

- KiCad step files: `build-steps/08-motor/`
- Picture: `out/renders/08-motor-top.png`

## Testing each step

Every step has a test sketch in `step-tests/` (see `step-tests/README.md`). Each step above says which sketch to upload, how to run it safely and what to expect.

- One command runs everything: `python sim/run_all_step_tests.py`. It runs the offline wiring check for all 8 steps (`sim/check_step_wiring.py`), then the Wokwi simulation of each step. `--wiring-only` runs just the free offline check.
- The Wokwi simulation needs a Wokwi CI token and CI minutes. The free plan's monthly minutes ran out on 2026-12-01, so steps 6, 7 and 8 were never simulated: the command prints `SKIPPED: Wokwi quota` for a step it cannot run and never counts it as a pass. Their wiring is still checked offline (`--wiring-only`).
- Current results, per step and with what is unproven: `step-tests/STATUS.md`.
- Nothing has been tested on hardware. A passing test, simulated or on the bench, is **not** approval to power up: the Power section below still applies.

## Bus wires (fit before step 6 testing)

- With all power disconnected, fit all row A and row C leads for the complete build, including the later servo and motor leads, and clip them before fitting the bus wires. Complete the independent VB- check before connecting U2 GND to AI56, as instructed below.
- Lay each bus wire along its strip on the copper side, over the joints. Do not push it through the end holes.
- Use tinned bus wire, about 20 AWG. The 18 AWG wire does not fit the 1.0 mm holes.

| From | To | Net |
|---|---|---|
| A2 | A59 | +5V |
| C2 | C58 | GND_LOAD |

With all power off and module and Uno wire ends disconnected, check: +5V must beep across A2 to A59. GND_LOAD must beep across C2 to C58. +5V must NOT beep with GND_LOAD.

## Whole board check (before the Power section)

Do this with every step and the bus wires on, all power disconnected, and the module and Uno ends of wires disconnected. It covers the whole board at once, as the step checks each cover only step 1 plus that step.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A9, A19, A24, A37, A47, A54, A56, A58, A59, M24, M28, AJ8, AJ59
- **GND_LOAD**: C2, C11, C21, C39, C49, C54, C56, C58
- **GND_LOGIC**: S26, S28, AI2, AI9, AI12, AI22, AI26, AI32, AI42, AI50, AI56
- **BTN1**: Y2, Y11
- **BTN2**: Z2, Z21
- **BTN3**: AA2, AA31
- **BTN4**: AB2, AB41
- **LCD_SCL**: AF2, AF9
- **LCD_SDA**: AE2, AE8
- **MOTOR_M1A**: W2, W56
- **MOTOR_M1B**: X2, X56
- **MP3_RX**: N22, N28
- **MP3_TX**: O2, O28
- **NEO_BLUE**: F2, F38
- **NEO_GREEN**: E2, E20
- **NEO_RED**: H2, H10
- **NEO_YELLOW**: G2, G48
- **SERVO_PWM**: V2, V54
- **START_LED**: AD2, AD50
- **START_SW**: AC2, AC50
- **UNO_D11**: J2, J22

Must NOT beep (each net against the three rails, and against every net on a neighbour strip, where a solder bridge would land), with modules and Uno disconnected. Investigate any beep:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at S26; MP3_RX at N22
- **BTN1** at Y2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; BTN2 at Z2; MOTOR_M1B at X2
- **BTN2** at Z2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; BTN3 at AA2
- **BTN3** at AA2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; BTN4 at AB2
- **BTN4** at AB2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; START_SW at AC2
- **LCD_SCL** at AF2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; LCD_SDA at AE2
- **LCD_SDA** at AE2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; START_LED at AD2
- **MOTOR_M1A** at W2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; MOTOR_M1B at X2; SERVO_PWM at V2
- **MOTOR_M1B** at X2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26
- **MP3_RX** at N22 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; MP3_TX at O2
- **MP3_TX** at O2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26
- **NEO_BLUE** at F2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; NEO_GREEN at E2; NEO_YELLOW at G2
- **NEO_GREEN** at E2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26
- **NEO_RED** at H2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; NEO_YELLOW at G2
- **NEO_YELLOW** at G2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26
- **SERVO_PWM** at V2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26
- **START_LED** at AD2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; START_SW at AC2
- **START_SW** at AC2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26
- **UNO_D11** at J2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26

GND_LOAD and GND_LOGIC beep through the Uno and the MDD3A once those are wired. That is expected (see Power). After reconnecting with power off, check resistance from +5V to both grounds; investigate persistent shorts or unexplained low resistance while accounting for module paths before applying power.

## Power (read before any supply is connected)

- Everything stays unpowered while you wire. Keep Uno USB unplugged.
- Never connect USB, the Uno barrel jack or the Uno Vin at the same time as the 5 V supply. The supply feeds the Uno 5V pin in this design, so that is a back-feed path.
- The motor driver's VB+ (A56) shares the +5V supply rail with the Uno 5V wire (A2). This matches the game README's single-supply note, which feeds both from the same breakout and supersedes its older wording, and matches the breadboard build. VB+ must never come from Uno USB or Vin.
- Never use a 9 V battery for the motor (FIT0458 is rated 3 to 7.5 V, 2.8 A stall).
- Confirm the supply is regulated 5.0 V nominal, current-limited, and rated for the Uno, LCD, DFPlayer, servo, motor and all four strips. Record its tolerance and verify polarity and unloaded voltage before connecting it; measure under load before you trust it. Confirm protection and ratings for the weakest conductor and connector.
- **No fuse and no bulk capacitor.** Both were removed from this build at the owner's decision. The owner reports that their physical build ran well; that was not verified here. Without a fuse, a short circuit lets the supply push its full current through the wiring: check resistance from +5V to both grounds with power off before every first connection and keep the supply where you can unplug it at once.
- WARNING: GND_LOAD and GND_LOGIC also join inside the MDD3A, where signal GND is VB-. If the VB- wire (C56) comes loose, motor current returns through the thin logic ground and the Uno. Check the VB- screw terminal to the PS1 negative terminal through C58 before connecting AI56, as described in step 8, before any motor test.
- Wire gauge: about 20 AWG for PS1-A58, PS1-C58, A56 and C56 to the MDD3A, the motor leads and the bus wires. Thinner hook-up wire is fine for signals.
- Strips and motor together: do not run full-white strips with the motor until the current is measured.
- Speaker: 8ohm 0.5W speaker. The firmware default volume is 30 (`alien-simon-says/game_settings.h`, `SETTING_AUDIO_VOLUME`). Check it against the speaker rating. Lower it before the first sound test, using the commissioning value 3.
- Motor inputs: the design has no pull-downs. With the driver unpowered, measure M1A and M1B to GND resistance at the control header; readings alone cannot prove bias because semiconductor paths may affect them. With the motor disconnected, observe the differential motor output through power-up, Uno reset, boot and shutdown using suitable differential measurement. Stop if a defined safe output cannot be demonstrated; pull-downs are an owner decision. Follow the step 08 README.
- Fit the bus wires (A2 to A59, C2 to C58) before step 6 testing. Do not rely on the strip copper alone for motor or LED current.
- `GND_LOAD` and `GND_LOGIC` join off the board inside the Uno and inside the MDD3A. Before the Uno and driver are wired they must not beep. Once wired, they beep through them, which is expected.
- The DFPlayer pins with no net (4, 5, 9, 10, 11, 12, 13, 14, 15, 16) stay unconnected.
- Follow every gate in `../alien-simon-says/README.md` (Power and physical limits). Verify the actual strips, servo, motor, speaker and supply ratings first.
- This guide is NOT power-up approval.

## Final: upload and try the game

After the checks and open safety gates above are resolved, upload the physical game sketch `../alien-simon-says/alien-simon-says.ino`. With the supply unplugged and USB unplugged, disconnect from the Uno header the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, which is soldered) and every peripheral signal jumper. Connect USB and upload, then unplug USB. With everything unpowered, refit the jumpers and check labels. USB and the 5 V supply are never connected together. The uploaded sketch starts running on USB, so the peripheral signals must stay disconnected throughout.

With the prepared FAT32 card fitted, perform a cold-start trial on the verified supply: press Start, play and check each colour and its sound, deliberately lose and observe the servo, motor and audio, then restart. Check the first sound command after cold start. Stop on unexpected motion, reset, voltage sag or heating. These observations do not replace the power and component-rating gates above.
