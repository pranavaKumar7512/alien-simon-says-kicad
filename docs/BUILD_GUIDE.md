# Build guide - Alien Simon Says on the 160 x 100 mm stripboard

Rev 2.0, 2026-11-30. Generated from `scripts/design.py` by `scripts/gen_docs.py`. Do not edit by hand: change the design and regenerate.

**Nothing is powered while you wire.** Read the Power section at the end before you connect any supply. This guide is **not** power-up approval.

Totals: 51 module wires, 3 direct module-to-module wires, 7 links, 11 cuts, 2 bus wires, 36 on-board part pads.

## How to read the holes

- Put the board on the bench with the component side up. The 160 mm side runs left to right.
- Column 1 is at the **left** edge. Row **A** is at the **top**.
- A hole name is the row letters, then the column number. `AI12` is row AI, column 12. `A1` is the top-left hole.
- Each row is one copper strip that runs left to right on the underside. All the holes in one row are joined, unless a cut breaks the strip.
- Count from the top-left hole. The grid is 60 columns and rows A to AJ.
- The board may have a few spare holes past column 60 and past row AJ. Never count them. Columns are always counted from the edge that holds column 1.

## Cuts (copper side, one hole each)

Each cut breaks one copper strip at one hole. Cut on the **copper side**.

1. Mark the hole. Push a spare wire down through it from the component (top) side.
2. Turn the board **left to right**, so the copper side faces you and column 1 is on the **right**. Row A is still at the top.
3. Count from the **right** edge. Hole number N from the right edge is column N. The cut tables give the same N for each cut. Do not count from the left edge when the board is flipped: the spare holes past column 60 sit there.
4. Check the wire in the hole. It must be the hole you want. Then cut with the stripboard cutter: turn it in the hole until the copper strip is broken there.
5. Check with the meter. The two sides of each cut must not beep. The cut checks are listed in each step.

## Tools and parts

| Ref | Part | Notes | Where |
|---|---|---|---|
| A1 | Arduino Uno R3 | Sits beside the board; 20 jumper wires to holes | off board, wire to the holes |
| U1 | DFPlayer Mini (MP3-TF-16P) | Two 1x8 female headers, 7 holes (17.78 mm) apart | on board, 16 holes |
| R1 | 1k | Series resistor Uno D11 -> DFPlayer RX | on board, 2 holes |
| LS1 | 8ohm 0.5W speaker | - | off board, wire to the holes |
| PS1 | Barrel jack breakout 5V | - | off board, wire to the holes |
| F1 | Inline fuse 3-5A | README power gate: fuse in the supply +5 V lead | off board, wire to the holes |
| C1 | 1000uF/10V | Bulk capacitor near the motor driver feed (README power gate) | on board, 2 holes |
| SW1 | BUTTON 1 | - | on board, 4 holes |
| SW2 | BUTTON 2 | - | on board, 4 holes |
| SW3 | BUTTON 3 | - | on board, 4 holes |
| SW4 | BUTTON 4 | - | on board, 4 holes |
| SW5 | Ring-lit START | - | off board, wire to the holes |
| DS1 | Grove 16x2 LCD | - | off board, wire to the holes |
| M1 | FS5106B servo | - | off board, wire to the holes |
| U2 | MAKER MDD3A | - | off board, wire to the holes |
| M2 | FIT0458 motor | - | off board, wire to the holes |
| STR1 | RED 6px WS2812B (D2) | - | off board, wire to the holes |
| STR2 | GREEN 6px WS2812B (D12) | - | off board, wire to the holes |
| STR3 | BLUE 6px WS2812B (D4) | - | off board, wire to the holes |
| STR4 | YELLOW 6px WS2812B (D3) | - | off board, wire to the holes |

Wire landing groups J1 to J11 and links W1 to W7 are holes and wires, not parts.

Tools and extras:

- Soldering iron, solder, multimeter with a continuity beep.
- Stripboard cutter.
- Insulated hook-up wire in the colours in the wire tables.
- Bus wire, about 20 AWG tinned, for the +5V and GND_LOAD strips (fit last, see the last section).
- Wire for heavy runs: about 20 AWG (18 AWG does not fit the 1.0 mm holes). Thinner hook-up wire is fine for signals.
- 6 x 6 mm tact switches: gently spread the legs to fit 3 holes by 2 rows (7.62 x 5.08 mm).
- 2 x 1x8 female headers for the DFPlayer (U1).
- Wire strippers and side cutters.

## Step 1 - Power

Fuse, 5 V input, capacitor, bus wires, Uno 5V and GND wires.

### Parts to solder on the board

| Ref | Part | Pin | Hole | Net |
|---|---|---|---|---|
| C1 | 1000uF/10V | 1 | A51 | +5V |
| C1 | 1000uF/10V | 2 | C51 | GND_LOAD |

- C1 layout position: + leg to A51, - leg to C51. Preferred fitting is across the MDD3A VB+ and VB- terminals (see Power). Fit exactly one of the two, or both if you have two capacitors.

### Uno and bus wires

- Stand the Arduino Uno R3 beside the board, not on it. Its USB port must face up, as in `build-steps/01-power/`. Its pins are wired in each step below.
- The Uno's two GND pins are joined inside the Uno. GND_LOAD and GND_LOGIC are also joined inside the MDD3A (its signal GND is VB-). Once those wires are on, they beep through the Uno and the driver. That is expected.
- Bus wires are NOT fitted here. They are the last job: see the last section.

### Off-board parts (wire them, do not solder them to the board)

- F1 Fuse 3-5A (Inline fuse 3-5A)
- PS1 5V Barrel (Barrel jack breakout 5V)

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin 5V | A2 | +5V | red (#FF0000) | hook-up wire |
| F1 pin 2 (2) | A58 | +5V | red (#FF0000) | about 20 AWG |
| Uno pin GND | C2 | GND_LOAD | black (#000000) | hook-up wire |
| PS1 pin 2 (GND) | C58 | GND_LOAD | light brown (#C4A484) | about 20 AWG |
| Uno pin GND | AI2 | GND_LOGIC | black (#000000) | hook-up wire |

| From | To | Net | Colour | Wire |
|---|---|---|---|---|
| PS1 pin 1 | F1 pin 1 | +5V_IN | red (#FF0000) | about 20 AWG |

### Check with the multimeter before step 2

Before you fit C1, check +5V and GND_LOAD: they must NOT beep.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A51, A58, A59
- **GND_LOAD**: C2, C51, C58
- **GND_LOGIC**: AI2

Must NOT beep. A chirp that fades is a capacitor charging (a bulk capacitor is across +5V and GND_LOAD, see Power). A steady beep is a short:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at AI2
- **GND_LOAD** at C2 must NOT beep with +5V at A2
- **GND_LOGIC** at AI2 must NOT beep with +5V at A2

### Look at

- KiCad step files: `build-steps/01-power/`
- Picture: `out/renders/01-power-top.png`

## Step 2 - Sound

DFPlayer socket, track cuts, 1k resistor, links, speaker.

### Parts to solder on the board

| Ref | Part | Pin | Hole | Net |
|---|---|---|---|---|
| U1 | DFPlayer Mini (MP3-TF-16P) | VCC | M28 | +5V |
| U1 | DFPlayer Mini (MP3-TF-16P) | RX | N28 | MP3_RX |
| U1 | DFPlayer Mini (MP3-TF-16P) | TX | O28 | MP3_TX |
| U1 | DFPlayer Mini (MP3-TF-16P) | DAC_R | P28 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | DAC_L | Q28 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | SPK1 | R28 | SPK1 |
| U1 | DFPlayer Mini (MP3-TF-16P) | GND | S28 | GND_LOGIC |
| U1 | DFPlayer Mini (MP3-TF-16P) | SPK2 | T28 | SPK2 |
| U1 | DFPlayer Mini (MP3-TF-16P) | IO1 | T35 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | GND2 | S35 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | IO2 | R35 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | ADKEY1 | Q35 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | ADKEY2 | P35 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | USB+ | O35 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | USB- | N35 | (not connected) |
| U1 | DFPlayer Mini (MP3-TF-16P) | BUSY | M35 | (not connected) |
| R1 | 1k | 1 | J22 | UNO_D11 |
| R1 | 1k | 2 | N22 | MP3_RX |

- DFPlayer: solder the two 1x8 female headers in the holes above. Do NOT plug the DFPlayer in until the checks below are done. Pins with no net stay unconnected.

### Off-board parts (wire them, do not solder them to the board)

- LS1 Speaker (8ohm 0.5W speaker)

### Cuts (copper side)

| Cut hole | Column N (top view: count N from left) | Flipped: count N from the right edge |
|---|---|---|
| M31 | 31 | 31 |
| N31 | 31 | 31 |
| O31 | 31 | 31 |
| P31 | 31 | 31 |
| Q31 | 31 | 31 |
| R31 | 31 | 31 |
| S31 | 31 | 31 |
| T31 | 31 | 31 |

### Links (insulated wire on the component side, soldered at both ends)

| Link | From | To | Net | Colour |
|---|---|---|---|---|
| W1 | A24 | M24 | +5V | red (#FF0000) |
| W3 | S26 | AI26 | GND_LOGIC | black (#000000) |

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin D11 | J2 | UNO_D11 | purple (#800080) | hook-up wire |
| Uno pin D10 | O2 | MP3_TX | blue (#0000FF) | hook-up wire |

### Check with the multimeter before step 3

Do these checks with the DFPlayer UNPLUGGED and the speaker NOT wired. The speaker reads about 8 ohm, and DFPlayer pins 7 and 10 are common inside the module, so a good board would beep.

Must beep together (same net, one piece of copper):
- **+5V**: A2, A24, A51, A58, A59, M24, M28
- **GND_LOGIC**: S26, S28, AI2, AI26
- **MP3_RX**: N22, N28
- **MP3_TX**: O2, O28
- **SPK1**: R9, R28
- **SPK2**: T9, T28
- **UNO_D11**: J2, J22

Must NOT beep. A chirp that fades is a capacitor charging (a bulk capacitor is across +5V and GND_LOAD, see Power). A steady beep is a short:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at S26; MP3_RX at N22; MP3_TX at O2; SPK1 at R9; SPK2 at T9; UNO_D11 at J2
- **GND_LOGIC** at S26 must NOT beep with +5V at A2; MP3_RX at N22; MP3_TX at O2; SPK1 at R9; SPK2 at T9; UNO_D11 at J2
- **MP3_RX** at N22 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; MP3_TX at O2; SPK1 at R9; SPK2 at T9; UNO_D11 at J2
- **MP3_TX** at O2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; SPK1 at R9; SPK2 at T9; UNO_D11 at J2
- **SPK1** at R9 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; SPK2 at T9; UNO_D11 at J2
- **SPK2** at T9 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; UNO_D11 at J2
- **UNO_D11** at J2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26

Cut checks:
- M31: M30 and M32 must NOT beep
- N31: N30 and N32 must NOT beep
- O31: O30 and O32 must NOT beep
- P31: P30 and P32 must NOT beep
- Q31: Q30 and Q32 must NOT beep
- R31: R30 and R32 must NOT beep
- S31: S30 and S32 must NOT beep
- T31: T30 and T32 must NOT beep

### After the checks: speaker and DFPlayer

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| LS1 pin 1 (SPK1) | R9 | SPK1 | grey (#808080) | hook-up wire |
| LS1 pin 2 (SPK2) | T9 | SPK2 | grey (#808080) | hook-up wire |

- Now plug the DFPlayer into its two headers.

### Look at

- KiCad step files: `build-steps/02-sound/`
- Picture: `out/renders/02-sound-top.png`

## Step 3 - Play buttons

Four buttons, strip cuts, links, Uno D6 D7 D8 A0.

### Parts to solder on the board

| Ref | Part | Pin | Hole | Net |
|---|---|---|---|---|
| SW1 | BUTTON 1 | 1 | AG12 | BTN1 |
| SW1 | BUTTON 1 | 1 | AG15 | BTN1 |
| SW1 | BUTTON 1 | 2 | AI12 | GND_LOGIC |
| SW1 | BUTTON 1 | 2 | AI15 | GND_LOGIC |
| SW2 | BUTTON 2 | 1 | AG22 | BTN2 |
| SW2 | BUTTON 2 | 1 | AG25 | BTN2 |
| SW2 | BUTTON 2 | 2 | AI22 | GND_LOGIC |
| SW2 | BUTTON 2 | 2 | AI25 | GND_LOGIC |
| SW3 | BUTTON 3 | 1 | AG32 | BTN3 |
| SW3 | BUTTON 3 | 1 | AG35 | BTN3 |
| SW3 | BUTTON 3 | 2 | AI32 | GND_LOGIC |
| SW3 | BUTTON 3 | 2 | AI35 | GND_LOGIC |
| SW4 | BUTTON 4 | 1 | AG42 | BTN4 |
| SW4 | BUTTON 4 | 1 | AG45 | BTN4 |
| SW4 | BUTTON 4 | 2 | AI42 | GND_LOGIC |
| SW4 | BUTTON 4 | 2 | AI45 | GND_LOGIC |


### Cuts (copper side)

| Cut hole | Column N (top view: count N from left) | Flipped: count N from the right edge |
|---|---|---|
| AG18 | 18 | 18 |
| AG28 | 28 | 28 |
| AG38 | 38 | 38 |

### Links (insulated wire on the component side, soldered at both ends)

| Link | From | To | Net | Colour |
|---|---|---|---|---|
| W4 | Y11 | AG11 | BTN1 | blue (#0000FF) |
| W5 | Z21 | AG21 | BTN2 | orange (#FFA500) |
| W6 | AA31 | AG31 | BTN3 | grey (#808080) |
| W7 | AB41 | AG41 | BTN4 | yellow (#FFFF00) |

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin D6 | Y2 | BTN1 | blue (#0000FF) | hook-up wire |
| Uno pin D7 | Z2 | BTN2 | orange (#FFA500) | hook-up wire |
| Uno pin D8 | AA2 | BTN3 | grey (#808080) | hook-up wire |
| Uno pin A0 | AB2 | BTN4 | yellow (#FFFF00) | hook-up wire |

### Check with the multimeter before step 4

Must beep together (same net, one piece of copper):
- **BTN1**: Y2, Y11, AG11, AG12, AG15
- **BTN2**: Z2, Z21, AG21, AG22, AG25
- **BTN3**: AA2, AA31, AG31, AG32, AG35
- **BTN4**: AB2, AB41, AG41, AG42, AG45
- **GND_LOGIC**: S26, S28, AI2, AI12, AI15, AI22, AI25, AI26, AI32, AI35, AI42, AI45

Must NOT beep. A chirp that fades is a capacitor charging (a bulk capacitor is across +5V and GND_LOAD, see Power). A steady beep is a short:
- **BTN1** at Y2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; BTN2 at Z2; BTN3 at AA2; BTN4 at AB2
- **BTN2** at Z2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; BTN3 at AA2; BTN4 at AB2
- **BTN3** at AA2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; BTN4 at AB2
- **BTN4** at AB2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26
- **GND_LOGIC** at S26 must NOT beep with +5V at A2

Cut checks:
- AG18: AG17 and AG19 must NOT beep
- AG28: AG27 and AG29 must NOT beep
- AG38: AG37 and AG39 must NOT beep

Switch legs and press test:
- SW1: legs AG12 and AG15 (same row) must beep together. That is the permanent pair. The legs are 7.62 x 5.08 mm apart, so spread them gently to fit.
- SW1: press it. AG12 must beep with AI12 while held. Released, it must NOT beep.
- SW2: legs AG22 and AG25 (same row) must beep together. That is the permanent pair. The legs are 7.62 x 5.08 mm apart, so spread them gently to fit.
- SW2: press it. AG22 must beep with AI22 while held. Released, it must NOT beep.
- SW3: legs AG32 and AG35 (same row) must beep together. That is the permanent pair. The legs are 7.62 x 5.08 mm apart, so spread them gently to fit.
- SW3: press it. AG32 must beep with AI32 while held. Released, it must NOT beep.
- SW4: legs AG42 and AG45 (same row) must beep together. That is the permanent pair. The legs are 7.62 x 5.08 mm apart, so spread them gently to fit.
- SW4: press it. AG42 must beep with AI42 while held. Released, it must NOT beep.
- AI12 (logic ground) must NOT beep with AJ12 (+5V neighbour strip). Meter again after the LCD step.

### Look at

- KiCad step files: `build-steps/03-buttons/`
- Picture: `out/renders/03-buttons-top.png`

## Step 4 - Start button

Ring-lit Start button, Uno A1 and A3.

### Off-board parts (wire them, do not solder them to the board)

- SW5 Start (Ring-lit START)

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| Uno pin A1 | AC2 | START_SW | yellow (#FFFF00) | hook-up wire |
| SW5 pin 1 (SW) | AC50 | START_SW | blue (#0000FF) | hook-up wire |
| Uno pin A3 | AD2 | START_LED | green (#00FF00) | hook-up wire |
| SW5 pin 3 (LED+) | AD50 | START_LED | green (#00FF00) | hook-up wire |
| SW5 pin 2 (COM) | AI50 | GND_LOGIC | black (#000000) | hook-up wire |

### Check with the multimeter before step 5

Must beep together (same net, one piece of copper):
- **GND_LOGIC**: S26, S28, AI2, AI12, AI15, AI22, AI25, AI26, AI32, AI35, AI42, AI45, AI50
- **START_LED**: AD2, AD50
- **START_SW**: AC2, AC50

Must NOT beep. A chirp that fades is a capacitor charging (a bulk capacitor is across +5V and GND_LOAD, see Power). A steady beep is a short:
- **GND_LOGIC** at S26 must NOT beep with +5V at A2; START_LED at AD2; START_SW at AC2
- **START_LED** at AD2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; START_SW at AC2
- **START_SW** at AC2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26

### Look at

- KiCad step files: `build-steps/04-start/`
- Picture: `out/renders/04-start-top.png`

## Step 5 - LCD

Grove LCD, +5 V lower strip link, Uno A4 A5.

### Off-board parts (wire them, do not solder them to the board)

- DS1 Grove Lcd (Grove 16x2 LCD)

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

Must beep together (same net, one piece of copper):
- **+5V**: A2, A24, A51, A58, A59, M24, M28, AJ8, AJ59
- **GND_LOGIC**: S26, S28, AI2, AI9, AI12, AI15, AI22, AI25, AI26, AI32, AI35, AI42, AI45, AI50
- **LCD_SCL**: AF2, AF9
- **LCD_SDA**: AE2, AE8

Must NOT beep. A chirp that fades is a capacitor charging (a bulk capacitor is across +5V and GND_LOAD, see Power). A steady beep is a short:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at S26; LCD_SCL at AF2; LCD_SDA at AE2
- **GND_LOGIC** at S26 must NOT beep with +5V at A2; LCD_SCL at AF2; LCD_SDA at AE2
- **LCD_SCL** at AF2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; LCD_SDA at AE2
- **LCD_SDA** at AE2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26

- AJ8 (+5V) must NOT beep with AI9 (logic ground). AI and AJ are neighbour strips. One solder bridge would short the supply.

### Look at

- KiCad step files: `build-steps/05-lcd/`
- Picture: `out/renders/05-lcd-top.png`

## Step 6 - LED strips

Four 6-pixel strips, Uno D2 D12 D4 D3.

### Off-board parts (wire them, do not solder them to the board)

- STR1 Red Strip (D2) (RED 6px WS2812B (D2))
- STR2 Green Strip (D12) (GREEN 6px WS2812B (D12))
- STR3 Blue Strip (D4) (BLUE 6px WS2812B (D4))
- STR4 Yellow Strip (D3) (YELLOW 6px WS2812B (D3))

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

Must beep together (same net, one piece of copper):
- **+5V**: A2, A9, A19, A24, A37, A47, A51, A58, A59, M24, M28, AJ8, AJ59
- **GND_LOAD**: C2, C11, C21, C39, C49, C51, C58
- **NEO_BLUE**: F2, F38
- **NEO_GREEN**: E2, E20
- **NEO_RED**: H2, H10
- **NEO_YELLOW**: G2, G48

Must NOT beep. A chirp that fades is a capacitor charging (a bulk capacitor is across +5V and GND_LOAD, see Power). A steady beep is a short:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at S26; NEO_BLUE at F2; NEO_GREEN at E2; NEO_RED at H2; NEO_YELLOW at G2
- **GND_LOAD** at C2 must NOT beep with +5V at A2; NEO_BLUE at F2; NEO_GREEN at E2; NEO_RED at H2; NEO_YELLOW at G2
- **NEO_BLUE** at F2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; NEO_GREEN at E2; NEO_RED at H2; NEO_YELLOW at G2
- **NEO_GREEN** at E2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; NEO_RED at H2; NEO_YELLOW at G2
- **NEO_RED** at H2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; NEO_YELLOW at G2
- **NEO_YELLOW** at G2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26

### Look at

- KiCad step files: `build-steps/06-strips/`
- Picture: `out/renders/06-strips-top.png`

## Step 7 - Servo

FS5106B servo, Uno D9.

### Off-board parts (wire them, do not solder them to the board)

- M1 Fs5106B Servo (FS5106B servo)

### Wires

| From | To hole | Net | Colour | Wire |
|---|---|---|---|---|
| M1 pin 2 (V+) | A54 | +5V | orange (#FFA500) | hook-up wire |
| M1 pin 3 (GND) | C54 | GND_LOAD | black (#000000) | hook-up wire |
| Uno pin D9 | V2 | SERVO_PWM | yellow (#FFFF00) | hook-up wire |
| M1 pin 1 (PWM) | V54 | SERVO_PWM | yellow (#FFFF00) | hook-up wire |

### Check with the multimeter before step 8

Must beep together (same net, one piece of copper):
- **+5V**: A2, A9, A19, A24, A37, A47, A51, A54, A58, A59, M24, M28, AJ8, AJ59
- **GND_LOAD**: C2, C11, C21, C39, C49, C51, C54, C58
- **SERVO_PWM**: V2, V54

Must NOT beep. A chirp that fades is a capacitor charging (a bulk capacitor is across +5V and GND_LOAD, see Power). A steady beep is a short:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at S26; SERVO_PWM at V2
- **GND_LOAD** at C2 must NOT beep with +5V at A2; SERVO_PWM at V2
- **SERVO_PWM** at V2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26

### Look at

- KiCad step files: `build-steps/07-servo/`
- Picture: `out/renders/07-servo-top.png`

## Step 8 - Motor

MDD3A driver and FIT0458 motor, Uno D5 A2.

### Off-board parts (wire them, do not solder them to the board)

- M2 Fit0458 Motor (FIT0458 motor)
- U2 Mdd3A (MAKER MDD3A)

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

Must beep together (same net, one piece of copper):
- **+5V**: A2, A9, A19, A24, A37, A47, A51, A54, A56, A58, A59, M24, M28, AJ8, AJ59
- **GND_LOAD**: C2, C11, C21, C39, C49, C51, C54, C56, C58
- **GND_LOGIC**: S26, S28, AI2, AI9, AI12, AI15, AI22, AI25, AI26, AI32, AI35, AI42, AI45, AI50, AI56
- **MOTOR_M1A**: W2, W56
- **MOTOR_M1B**: X2, X56

Must NOT beep. A chirp that fades is a capacitor charging (a bulk capacitor is across +5V and GND_LOAD, see Power). A steady beep is a short:
- **+5V** at A2 must NOT beep with GND_LOAD at C2; GND_LOGIC at S26; MOTOR_M1A at W2; MOTOR_M1B at X2
- **GND_LOAD** at C2 must NOT beep with +5V at A2; MOTOR_M1A at W2; MOTOR_M1B at X2
- **GND_LOGIC** at S26 must NOT beep with +5V at A2; MOTOR_M1A at W2; MOTOR_M1B at X2
- **MOTOR_M1A** at W2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26; MOTOR_M1B at X2
- **MOTOR_M1B** at X2 must NOT beep with +5V at A2; GND_LOAD at C2; GND_LOGIC at S26

Before any motor test: secure the VB- wire (C56) and meter it to GND_LOAD. It must beep. A loose C56 sends motor current back through the thin logic ground and the Uno.

### Look at

- KiCad step files: `build-steps/08-motor/`
- Picture: `out/renders/08-motor-top.png`

## Last: bus wires (fit after every step)

- Fit the bus wires only after every row A and row C lead is soldered and clipped.
- Lay each bus wire along its strip on the copper side, over the joints. Do not push it through the end holes.
- Use tinned bus wire, about 20 AWG. The 18 AWG wire does not fit the 1.0 mm holes.

| From | To | Net |
|---|---|---|
| A2 | A59 | +5V |
| C2 | C58 | GND_LOAD |

Then check: +5V must beep across A2 to A59. GND_LOAD must beep across C2 to C58. +5V must NOT beep with GND_LOAD.

## Power (read before any supply is connected)

- Everything stays unpowered while you wire. Keep Uno USB unplugged.
- Never connect USB, the Uno barrel jack or the Uno Vin at the same time as the 5 V supply. The supply feeds the Uno 5V pin in this design, so that is a back-feed path.
- The motor driver's VB+ (A56) shares the +5V supply rail with the Uno 5V wire (A2). This matches the game README's single-supply note, which feeds both from the same breakout and supersedes its older wording, and matches the breadboard build. VB+ must never come from Uno USB or Vin.
- Never use a 9 V battery for the motor (FIT0458 is rated 3 to 7.5 V, 2.8 A stall).
- Confirm the 5 V supply is regulated, fused and rated for: Uno, LCD, DFPlayer, servo, motor and all four strips. Measure it under the load before you trust it.
- Fuse F1 (3 to 5 A) must be in the supply's +5 V lead, next to the barrel breakout.
- Capacitor C1 (1000 uF, 10 V, + leg to +5V). Preferred: solder it across the MDD3A VB+ and VB- screw terminals, + leg to VB+, with short leads (README asks for this position). The holes A51/C51 are the layout position shown in KiCad. Fit exactly one of the two, or both if you have two capacitors.
- OPEN DECISION before step 8: omit the MDD3A signal-ground wire (U2 GND to AI56)? The design wires it. The README wiring does not. Decide this first.
- WARNING: GND_LOAD and GND_LOGIC also join inside the MDD3A, where signal GND is VB-. If the VB- wire (C56) comes loose, motor current returns through the thin logic ground and the Uno. Secure C56 and meter it to GND_LOAD before any motor test.
- Wire gauge: about 20 AWG for PS1-F1, F1-A58, PS1-C58, A56 and C56 to the MDD3A, the motor leads and the bus wires. Thinner hook-up wire is fine for signals.
- Strips and motor together: do not run full-white strips with the motor until the current is measured.
- Speaker: 8ohm 0.5W speaker. The firmware default volume is 30 (`alien-simon-says/game_settings.h`, `SETTING_AUDIO_VOLUME`). Check it against the speaker rating. Lower it before the first sound test, for example to 10.
- Motor inputs: the design has no pull-downs. With the motor unplugged and the driver powered but the Uno held in reset, M1A and M1B must read near 0 V to GND. If they do not, the README calls for 10 k pull-downs, which are not in this design.
- Bus wires (A2 to A59, C2 to C58) are the last job. Do not rely on the strip copper alone for motor or LED current.
- `GND_LOAD` and `GND_LOGIC` join off the board inside the Uno and inside the MDD3A. Before the Uno and driver are wired they must not beep. Once wired, they beep through them, which is expected.
- The DFPlayer pins with no net (4, 5, 9, 10, 11, 12, 13, 14, 15, 16) stay unconnected.
- Follow every gate in `../alien-simon-says/README.md` (Power and physical limits). Verify the actual strips, servo, motor, speaker and supply ratings first.
- This guide is NOT power-up approval.
