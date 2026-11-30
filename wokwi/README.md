# Play the stripboard wiring in Wokwi

1. In VS Code choose **File > Open Folder** and open this `wokwi` folder.
2. Click `diagram.json`, press **F1**, choose **Wokwi: Start Simulator**.
   (Needs the Wokwi extension with a licence; F1 > "Wokwi: Request a New License".)
3. Click the grey **Start** button, watch the strips, then repeat the colours on
   the four black buttons (left to right: Button 1 to 4).

The circuit shows direct wires. They are the same connections the stripboard
makes, generated from `../docs`. The game code in `alien-simon-says/` is a copy
of the firmware; edit the original game repo, then rebuild from the KiCad folder:

```sh
python sim/make_wokwi_project.py
```

The sound module is a stand-in (no audio), and the motor and driver are drawings
that do not move. This does not test power or prove anything is safe to wire up.
