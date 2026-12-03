# 03-buttons Wokwi project

These are generated copies of the project in `../../../step-tests/03-buttons/`.
Edit the sources there, then run `python sim/gen_step_sims.py` from the repository root.

- `diagram.json`: steps 1 through this step.
- `diagram-alone.json`: power and this step; step 08 also includes the GO button from step 03.
- `step_03_buttons/step_03_buttons.ino`: this step's test sketch.
- `wokwi.toml`: firmware paths and shared custom-chip binary paths.
- `chips/`: copies of the custom-chip source and definitions used in the diagrams. The
  tracked chip binaries are shared from `../../../wokwi/chips/`.

Open this folder in VS Code with the Wokwi extension, then open `diagram.json`.
Install the Arduino Uno core and Adafruit NeoPixel library for Arduino CLI and compile
the sketch from this folder before starting Wokwi:

```sh
arduino-cli compile --fqbn arduino:avr:uno --output-dir build step_03_buttons
```

To view the alone circuit, open `diagram-alone.json`; to simulate it, temporarily use
it as `diagram.json` (restore the generated file afterwards). See the source step's
README for test details and hardware precautions. The new folder, compilation and
Wokwi simulation were not verified in the editor; the offline wiring check does not
prove firmware behaviour or physical electrical safety.
