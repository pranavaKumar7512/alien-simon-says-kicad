# Step 05 - LCD: bench test and simulation

**Prerequisite: build step 01 (power) first.** This test needs its Uno 5V and GND wires and the supply barrel jack (`build-steps/01-power`); both diagrams here include them, and `diagram-alone.json` is step 01 plus this step only.

Checks the Grove 16x2 LCD (JHD1804, DS1) of build step 5 (`build-steps/05-lcd`) on the Uno's
I2C bus: the LCD must answer every transfer at address 0x3E (no NACK), the fixed row 0 text
and the counting row 1 are written, and the count reaches 20 with zero failed transfers.

| Signal | Uno pin | LCD pin | Net |
|---|---|---|---|
| SDA | A4 | DS1 pin 2 | LCD_SDA |
| SCL | A5 | DS1 pin 1 | LCD_SCL |

The LCD's +5 V (DS1 pin 3, via link W2 on the lower strip) and GND (DS1 pin 4) are part of this
step's wiring but are not checked by the sketch (see "What the simulation does NOT prove").

## Files

- `step_05_lcd/step_05_lcd.ino` - the test sketch.
- `scenario.yaml` - Wokwi scenario: waits for `STATE lcd COUNT 0010 nack=0`, then for the verdict
  `PASS lcd COUNT 0020 nack=0`.
- `diagram.json` ("upto": steps 1-5) and `diagram-alone.json` ("alone": power step + step 5).
  Generated from `docs/` by `python sim/gen_step_sims.py`; do not edit.
- `wokwi.toml` - generated; reuses the project chips in `../../wokwi/chips`.

## What the sketch shows

- Row 0, fixed: `STEP 05 LCD TEST`.
- Row 1: `COUNT 0001` ... `COUNT 0020` (one step per 250 ms), then `PASS COUNT 0020`.
- Serial 9600 baud: `READY step_05_lcd`, then one line every 250 ms:
  `STATE lcd COUNT nnnn nack=0`, then `PASS lcd COUNT 0020 nack=0`.
- Every LCD transfer is checked. A NACK or a bus timeout (`Wire.setWireTimeout`) adds one to
  `nack`; after that the sketch prints `FAIL lcd nack=N count=nnnn` and shows `FAIL nack=N`
  on row 1. The failure is latched.
- D13 (no Serial Monitor needed): slow blink (1 s) while counting, fast blink (100 ms) on PASS,
  3 flashes then a pause on FAIL.

## Run in simulation

Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` in the environment. Each run uses
Wokwi CI minutes.

```sh
python sim/run_step_test.py 05-lcd                       # both diagrams, PASS/FAIL, exit code
python sim/run_step_test.py 05-lcd --fault DS1:1         # remove the LCD SCL wire: must FAIL
python sim/run_step_test.py 05-lcd --fault DS1:2         # remove the LCD SDA wire: must FAIL
python sim/run_step_test.py 05-lcd --fault DS1:3         # remove the LCD +5 V wire: recorded, see below
```

Results (2026-12-01):

| Run | upto | alone | Note |
|---|---|---|---|
| compile (`arduino-cli`) | PASS | PASS | 7416 of 32256 bytes program, 558 of 2048 bytes RAM |
| normal | PASS | PASS | `PASS 05-lcd [upto]` / `[alone]`, exit 0 |
| `--fault DS1:1` (LCD SCL wire) | FAIL | FAIL | `FAIL lcd nack=243`/`245 count=0020`, timeout, exit 1 |
| `--fault DS1:2` (LCD SDA wire) | FAIL | FAIL | `FAIL lcd nack=243`/`245 count=0020`, timeout, exit 1 |
| `--fault DS1:3` (LCD +5 V wire) | **PASS** | **PASS** | not modelled: see below |

The +5 V wire is not checked. The chip ignores VCC, so a missing +5 V wire changes nothing
in the simulation. A pass says nothing about +5 V: check it with a meter on the bench.

A screenshot of the LCD text was not taken: the Wokwi free-plan CI quota ran out during this
run. The text on the chip has not been seen in the simulation. The serial verdict proves that
every LCD transfer was acknowledged, not what the glyphs look like.

A person must observe the actual LCD text; acknowledgements alone do not verify it.

## Run on the bench

The USB-only instructions immediately below apply to the step-only bench. On a populated bench with loads, use the isolation procedure below for upload, then run from the supply only after the applicable gates and meter checks.

This step needs **USB only. Never connect USB and the 5 V supply at the same time**; keep the
supply unplugged (the barrel-jack wire at PS1 stays unplugged).

1. Supply unplugged, Uno USB connected, upload `step_05_lcd`
   (Arduino IDE, or `arduino-cli compile --fqbn arduino:avr:uno` then `arduino-cli upload`).
2. Look at the LCD: within about 1 s row 0 shows `STEP 05 LCD TEST`, row 1 counts up
   `COUNT 0001` ... and after about 5 s shows `PASS COUNT 0020` and stays there.
3. Without the Serial Monitor: D13 blinks slowly while counting, then fast (100 ms) = PASS.
   Serial Monitor at 9600 baud (optional): `STATE lcd COUNT ...`, then `PASS lcd COUNT 0020 nack=0`.
4. Sound: none expected. This sketch plays no audio; the DFPlayer is not driven.
   Motion: none expected. The servo is not attached and the motor driver inputs are held LOW.
5. Expected result: PASS on the LCD, the serial verdict, fast D13 blink.
6. FAIL (3 flashes on D13, `FAIL nack=N` on the LCD): check the LCD SDA wire (A4 to DS1 pin 2)
   and SCL wire (A5 to DS1 pin 1) and their holes (AE2/AE8 and AF2/AF9), then rerun.
   If the LCD stays blank with PASS on the serial line, check the LCD's own power (+5 V and GND
   at its pins) and contrast, then meter the holes listed in `docs/BUILD_GUIDE.md` step 5.

On boot the sketch drives D5 and A2 LOW, clears the four strips and leaves the servo unattached,
D9 and D10 are never used. A populated bench requires the isolation procedure below.

For USB upload on a populated bench with loads:

1. Unplug the 5 V supply and unplug USB.
2. Disconnect the 5V jumper and every peripheral signal jumper **at the Uno header**. The 5V jumper is on the Uno pin labelled **5V**, not analog pin A2 and not board hole A2, which is soldered.
3. Connect USB and upload, then unplug USB. The uploaded sketch starts running on USB, so keep the peripheral signals disconnected throughout.
4. With everything unpowered, refit the jumpers and check their labels. USB and the 5 V supply are never connected together.


## Safety

Passing this test is not approval to power up. The README safety gates still apply: no
fuse, meter +5 V against both grounds before connecting the supply, and the game
repository's power gates.

## What the simulation does NOT prove

- Power wiring: the +5 V and GND wires of the LCD are not checked (`--fault DS1:3` passes).
  The LCD's power, current and soldering are checked only by meter on the bench.
- The text on the LCD: the serial verdict proves the transfers were acknowledged, not what the
  glyphs look like. No screenshot was taken (Wokwi quota).
- Contrast, backlight and the real JHD1804 module's timing beyond the Seeed command sequence.
- Other parts in the diagram: the DFPlayer is a mock without audio; the motor and driver
  drawings do not move; strips and servo need a screenshot to judge (not part of this step).
- Contact quality, cold joints, and a wire that is present but shorted to a neighbour hole.
