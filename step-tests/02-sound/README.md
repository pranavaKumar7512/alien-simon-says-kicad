# Step 02 - sound: bench test and simulation

**Prerequisite: build step 01 (power) first.** This test needs its Uno 5V and GND wires and the supply barrel jack (`build-steps/01-power`); both diagrams here include them, and `diagram-alone.json` is step 01 plus this step only.

Checks the DFPlayer Mini (MP3-TF-16P) and its serial link from build step 2
(`build-steps/02-sound`): the Uno sends a set-volume command and a play-track-1 command
through the 1 kOhm resistor R1 (D11 -> R1 -> DFPlayer RX), and the DFPlayer replies on its
TX line to D10. The test passes only when a valid-checksum DFPlayer finish reply identifies track 1. Listening still requires a person.

| Signal | Uno pin | Wire |
|---|---|---|
| Uno TX to DFPlayer RX | D11 through R1 (1k) | `U1` pin 2 (RX) |
| DFPlayer TX to Uno RX | D10 | `U1` pin 3 (TX) |

The pins are the game firmware's (`MP3_RX_PIN` 10, `MP3_TX_PIN` 11). Track 1 is
`0001-button1.mp3`; volume is 3 of 30 (the game uses up to 30; this test stays low).

Start (strips, buttons, Start, LCD) belongs to later steps; none of it is in this test.

## Files

- `step_02_sound/step_02_sound.ino` - the test sketch. It sends the volume and play commands as raw
  DFPlayer frames (no library), prints each command's bytes on serial, then waits for the
  "play finished" reply (command `0x3D`).
- `scenario.yaml` - Wokwi scenario: waits for `READY`, then for the play command bytes
  `7E FF 06 12 00 00 01 FE E8 EF` in a STATE line, then for `PASS sound track=1 vol=3`.
- `diagram.json` ("upto": steps 1-2) and `diagram-alone.json` ("alone": power step + step 2).
  Generated from `docs/` by `python sim/gen_step_sims.py`; do not edit. The two files are identical
  here because step 1 is the only other step in the "alone" set and it is in both diagrams.
- `wokwi.toml` - generated; reuses the project chips in `../../wokwi/chips`.

## Run in simulation

Needs `arduino-cli`, `wokwi-cli` and `WOKWI_CLI_TOKEN` in the environment. Each run uses
Wokwi CI minutes.

```sh
python sim/run_step_test.py 02-sound                       # compile, both diagrams, PASS/FAIL, exit code
python sim/run_step_test.py 02-sound --fault U1:2          # cut the DFPlayer RX wire (signal): must FAIL
python sim/run_step_test.py 02-sound --fault A1:5          # cut the Uno +5V wire: recorded, see below
python sim/run_step_test.py 02-sound --fault U1:1          # cut the DFPlayer VCC (+5V) wire: recorded
```

Expected serial for the updated sketch (not re-simulated):

```
READY step_02_sound
TX volume 7E FF 06 06 00 00 03 FE F2 EF
TX play 7E FF 06 12 00 00 01 FE E8 EF
STATE sound track=1 vol=3 finished=0 cmd=7E FF 06 12 00 00 01 FE E8 EF   (repeats)
PASS sound track=1 vol=3 cmd=7E FF 06 12 00 00 01 FE E8 EF finished=1    (repeats)
```

The wokwi-cli serial log file stops at the text the scenario matched (`PASS sound track=1 vol=3`),
so in `out/work-steptests/` the PASS line can look shorter than the sketch's full line.

Historical results for the previous sketch (2026-12-01; not validation of the updated sketch):

| Run | upto | alone |
|---|---|---|
| normal | PASS | PASS |
| `--fault U1:2` (DFPlayer RX signal wire) | FAIL (no finish reply; timeout, exit 42) | FAIL |
| `--fault A1:5` (Uno +5V wire) | **PASS** | **PASS** |
| `--fault U1:1` (DFPlayer VCC/+5V wire) | **PASS** | **PASS** |

**The simulation does not check +5V wiring for this step.** The DFPlayer mock needs no supply
in the model, so a cut +5V wire still passes. Check +5V with a meter on the bench (below).

## Run on the bench

The USB-only instructions immediately below apply to the step-only bench. On a populated bench with loads, use the isolation procedure below for upload, then run from the supply only after the applicable gates and meter checks.

This step needs **USB only. Never connect USB and the 5 V supply at the same time**; keep the
supply unplugged and the PS1 barrel-jack wire unplugged from the supply.

Before the test:

1. The SD card holds the files from `sdcard/card-mp3/` in its `/mp3/` folder (FAT32). Track 1 is
   `0001-button1.mp3`.
2. The DFPlayer and speaker follow the build guide order: solder only the board ends of the
   DFPlayer wires; the DFPlayer ends and the speaker come after the step-2 meter checks.
3. Speaker wires to SPK1 and SPK2 only (never to the board).

Procedure:

1. Supply unplugged, Uno on USB. Upload `step_02_sound` (Arduino IDE, or
   `arduino-cli compile --fqbn arduino:avr:uno` then `arduino-cli upload`).
2. Open the Serial Monitor at 9600 baud (optional). Expect `TX volume ...`, `TX play ...`,
   the `STATE sound ...` line, then `PASS sound track=1 vol=3 ...` repeating.
3. Listen: track 1 (button 1 cue) should play once, quietly, through the speaker.
4. Without the Serial Monitor, read D13 (on-board LED):
   - slow blink (500 ms on / 500 ms off, 1 s period) = waiting for the DFPlayer;
   - fast blink (100 ms on / 100 ms off) = PASS, the track finished;
   - 3 short flashes, then a pause = FAIL (no finish reply in 15 s).
5. A FAIL with no sound: check the R1 resistor, the RX/TX wires, the card and its file names, and
   the speaker wires. Do not raise the volume to hear it better.

No LCD is fitted at this step (the LCD is step 05), so D13 is the only indicator besides the
speaker and the Serial Monitor.

For USB upload on a populated bench with loads:

1. Unplug the 5 V supply and unplug USB.
2. Disconnect the 5V jumper and every peripheral signal jumper **at the Uno header**. The 5V jumper is on the Uno pin labelled **5V**, not analog pin A2 and not board hole A2, which is soldered.
3. Connect USB and upload, then unplug USB. The uploaded sketch starts running on USB, so keep the peripheral signals disconnected throughout.
4. With everything unpowered, refit the jumpers and check their labels. USB and the 5 V supply are never connected together.


## Safety

- USB and the 5 V supply are never connected together. The DFPlayer is powered from the Uno's +5V
  net on USB, which is fine for this step only because no strip, servo or motor is on that net yet.
- Volume is kept at 3 of 30 on the bench. Do not raise it to match the game's setting.
- Passing this test is not approval to power up. The README safety gates still apply: no
  fuse, meter +5 V against both grounds before connecting the supply, and the game
  repository's power gates.

## What the simulation does NOT prove

- **Sound.** The DFPlayer is a protocol mock (`wokwi/chips/dfplayer-mock`) with no audio, and the
  speaker is a visual stand-in. Listen on the bench. The mock's "finished" reply is a model, not the
  real module's timing.
- **Power wiring.** +5V cuts (`A1:5`, `U1:1`) still pass in simulation. Meter the +5V net at the
  DFPlayer VCC and the Uno 5V pin.
- **The card.** The SD card's contents, file names and FAT32 format are not simulated; a real module
  with a missing or misnamed `/mp3/0001*.mp3` stays silent and only the FAIL path shows it.
- **Electrical behaviour.** The 1 kOhm value of R1, the 1.5 s DFPlayer boot wait and the 200 ms command
  gap are our choices, not measured. SoftwareSerial timing at 9600 baud on real hardware is not checked.
- **Soldering and contact quality**, and the speaker's loudness at volume 3.
- Strips, servo, motor and driver: not part of this step. The motor and MDD3A drawings in the
  diagram do not move.
