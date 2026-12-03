# Step 08 – motor bench test

**Prerequisites:** Step 01 power wiring and the red play button SW1 from step 03. SW1 supplies GO on the bench. Wire Uno D6 to `Y2`, SW1 pin 1 to `Y11` and SW1 pin 2 to `AI12`. The other three play buttons are optional for this test. Complete the power and motor gates in the game README and [build guide](../../docs/BUILD_GUIDE.md) before applying supply power. Passing this test is not approval to power up.

## Select the sketch before connecting the motor

The same sketch builds two different programs. The **default program requires the motor to stay unplugged**. Only this program contains the full-level wire taps. The connected-motor program accepts one SW1 press per boot and can only run a limited forward burst. Secure the motor, keep the shaft clear and leave the motor disconnected until you have identified the connected-motor program on the Uno.

From the repository root, compile the build you intend to use. The output directories below keep the images separate.

```sh
arduino-cli compile --fqbn arduino:avr:uno --output-dir step-tests/08-motor/build/disconnected step-tests/08-motor/step_08_motor
arduino-cli compile --fqbn arduino:avr:uno --build-property compiler.cpp.extra_flags=-DMOTOR_CONNECTED=1 --output-dir step-tests/08-motor/build/connected step-tests/08-motor/step_08_motor
```

## Before power

1. Unplug the supply and USB. Disconnect both FIT0458 motor leads from the MDD3A **motor-output screw terminals** marked M1A and M1B. Insulate the four unused encoder leads individually. The **control header** also has pins marked M1A and M1B. These are the inputs from D5 and analog A2. Leave its 5V0 **output** unconnected.
2. Fit and secure the VB− wire to `C56`. Before fitting the signal-ground wire to `AI56` (or with that wire isolated at the driver on an assembled board), tug-test the VB− connection. Probe the **driver VB− screw terminal itself** and the **PS1 negative terminal** at the other end of the return through `C58`. Require low resistance close to that of the shorted probes. Probing `C56` to `C58` only checks row C. A fitted signal ground can mask an open VB− return via the Uno, and a loose VB− can send motor current through the logic ground. Follow the build guide's signal-ground decision before proceeding. Restore the documented connection after the isolated test, with all power off.
3. With the driver unpowered and the two Uno signal leads isolated, measure resistance from **each MDD3A control input** to its header GND. Verify a defined pull-down path on the fitted driver. A powered DMM reading near 0 V can occur on a floating input because the meter itself pulls it toward ground. If either input floats or the bias is inconclusive, stop before powering the driver. Floating inputs require pull-downs under the game's motor gates. Resolve this with the owner before proceeding.
4. Before the first supply connection and after any wiring change, check +5V against GND_LOAD and GND_LOGIC in resistance mode with all power removed. Stop for a persistent short or unexplained low resistance. Fit and verify the row A and C bus wires before load tests. This design has no fuse or bulk capacitor. Verify the supply, leads and connectors against the build's power gates, and keep the supply disconnect within reach.

## Isolated USB upload for either build

1. Start with the **supply unplugged and USB unplugged**. Keep the motor disconnected for both uploads.
2. At the Uno header, disconnect the jumper from the pin labelled **5V** and **every peripheral signal jumper**. Uno analog pin A2 carries M1B. Stripboard hole `A2` is soldered and stays in place.
3. Connect USB and upload the selected image. The uploaded sketch starts running on USB, so keep every signal jumper disconnected. Before unplugging USB, verify the repeating `WAIT_GO` line at 9600 baud with the jumpers still off. The default build says `1 METER`. The connected-motor build says `1 MOTOR FWD`. Stop on an upload error or mismatched label. **Unplug USB.**
4. With everything unpowered, refit the jumpers and check their labels. **USB and the 5 V supply are never connected together. Never power the strips, servo or motor from USB.**

For step 3, replace `PORT` with the Uno port and `MODE` with the selected directory name (`disconnected` or `connected`).

```sh
arduino-cli upload --fqbn arduino:avr:uno --port PORT --input-dir step-tests/08-motor/build/MODE step-tests/08-motor/step_08_motor
```

## Disconnected-output test – four presses

Upload the default build using the isolated procedure above. Leave the motor **unplugged from both output terminals**. Use only the regulated 5.0 V nominal supply for the bench run. Follow the build guide's polarity and voltage checks before connecting it.

Monitor the **differential voltage across the two motor-output screws** using a suitable differential probe or two channels referenced to driver ground with channel subtraction. Never attach an earth-referenced scope ground clip to a motor output. With SW1 released, capture power-up, Uno reset, bootloader exit and power-down. Require no unintended drive pulse throughout. Stop if the trace shows drive or the reset state cannot be verified. Power up again with the motor disconnected for the following checks.

Wait for the slow D13 blink, then press and release SW1 once per row. The LCD, if installed, shows the **next** stage after each press.

| Press | Stage run | What to observe |
|---|---|---|
| 1 | METER | Both control-header inputs are driven LOW at rest. This operating check follows the separate unpowered bias check. |
| 2 | WIRE TAP | Capture M1A HIGH for 300 ms with M1B LOW, then M1B HIGH for 300 ms with M1A LOW. Verify each input at the driver and the corresponding polarity across the output screws. Stop for a missing or unexpected pulse. |
| 3 | BURST FWD | Capture a forward PWM burst on D5 at the M1A input and across the outputs. |
| 4 | BURST REV | Capture a reverse software-PWM burst on analog A2 at M1B. Verify the opposite output polarity, then both inputs LOW and drive stopped. D13 blinks fast. |

Each PWM burst ramps up, holds and ramps down over 500 ms with duty limited to 51/255 (20%). Individual pulses can approach the supply voltage. The 20% limit is on duty, not peak pulse voltage. A handheld meter can miss the taps and bursts. Reverse is a disconnected wiring test only. Unplug the supply when finished.

## Connected-motor test – one press per power-up, two presses total

1. **Keep the motor unplugged.** Use the isolated upload procedure to install the connected build and verify `1 MOTOR FWD` before connecting the motor. A reset or power cycle of this build returns to the same one-burst stage.
2. With the supply and USB unplugged, connect the secured motor with its shaft unloaded. Apply the supply with SW1 released. **Press and release SW1 once** for one 500 ms forward burst at duty ≤51/255. Observe direction, shaft motion, supply voltage and stop. If it stalls, the supply sags, or the driver gets warm, cut power and investigate before fitting the load. Do not increase duty to make it start.
3. **Unplug the supply** and wait for the shaft to stop before fitting the intended load. Leave USB unplugged. Apply the supply with SW1 released. **Press and release SW1 once** for the same limited burst. Watch the load, supply voltage and motor stop. Cut power for a stall, sag or warming driver. Unplug the supply after the test.

D13 blinks slowly while waiting for GO, stays on during drive and blinks fast when the build's sequence finishes. An optional step 05 LCD shows `PASS motor` at completion. There is no motion or current sensor in this sketch. Confirm shaft motion and stop by observation. Completion alone leaves motor starting torque, current and supply margin unverified.

The FIT0458 is rated for 3–7.5 V with up to 2.8 A stall current. Never use a 9 V battery for it. Feed VB+ from the supply only, never from USB, Uno 5V alone or Vin. Do not run full-white strips with the motor until the current has been measured. This test clears the strips and leaves the servo idle.

## Simulation

`scenario.yaml` targets the **default disconnected-output build**. Its four serial `g` commands correspond to the four SW1 presses above. It samples the two simulated MDD3A input pins during the taps and waits for each burst to finish. Both generated diagrams include SW1. The motor drawing has no mechanical or current model. Simulation cannot verify motor motion, power wiring, torque, heat, soldering, braking or reset bias.

```sh
python sim/run_step_test.py 08-motor
python sim/run_step_test.py 08-motor --fault A1:11
python sim/run_step_test.py 08-motor --fault A1:20
python sim/run_step_test.py 08-motor --fault A1:5
```

The first two faults cut the M1B and M1A signal wires, respectively. Their matching tap checks should fail. The last fault cuts the Uno 5V wire, outside the signal-only model. The revised scenario has not been run. Earlier runs were blocked by the Wokwi CI quota, so the serial actions, pin sampling and fault results still need simulator verification.
