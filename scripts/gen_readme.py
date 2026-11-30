"""Write the repository front page (README.md) and its pictures (docs/images).

Wire, hole, cut and link tables come straight from design.py, so the page cannot
drift from the board. Pictures are cropped and resized copies of out/renders.

Run with KiCad's Python (has Pillow):
  "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/gen_readme.py
"""
import os
import sys

from PIL import Image, ImageChops, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design as d  # noqa: E402

GAME = "https://github.com/pranavaKumar7512/alien-simon-says-arduino"
IMG = os.path.join(ROOT, "docs", "images")


def crop(name, out=None, width=1600, margin=30):
    """Trim the empty render background (a vertical gradient) and resize."""
    im = Image.open(os.path.join(ROOT, "out", "renders", name + ".png")).convert("RGB")
    w, h = im.size
    background = im.crop((0, 0, 1, h)).resize((w, h))
    diff = ImageChops.difference(im, background).convert("L").point(lambda v: 255 if v > 45 else 0)
    box = diff.filter(ImageFilter.MinFilter(3)).getbbox() or (0, 0, w, h)
    box = (max(0, box[0] - margin), max(0, box[1] - margin), min(w, box[2] + margin), min(h, box[3] + margin))
    im = im.crop(box)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    os.makedirs(IMG, exist_ok=True)
    path = os.path.join(IMG, (out or name) + ".jpg")
    im.save(path, quality=90, optimize=True)
    return "docs/images/%s.jpg" % (out or name)


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


# what the builder does in each step (the tables below give the exact holes)
STEP_TEXT = {
    "power": "Bring in the 5 V supply through the inline fuse, fit the bulk capacitor and run the Uno's 5 V "
             "and two ground wires. Row **A** is the +5 V strip, row **C** the load ground, row **AI** the logic ground. "
             "The two heavy bus wires under rows A and C go on **last**, after every other lead on those rows.",
    "sound": "Fit the two female header strips for the DFPlayer, **cut the eight strips between its pin rows**, then add "
             "the 1 kOhm resistor, three wire links and the speaker.",
    "buttons": "Fit the four play buttons, make three cuts to separate them, and link each button to its Uno wire row.",
    "start": "Wire the ring-lit Start button: switch, shared common and ring light. No resistor on the light.",
    "lcd": "Run the long +5 V link to the bottom row, then wire the LCD's power and I2C lines.",
    "strips": "Wire the four LED strips: power, ground and one data line each. The strips are not chained.",
    "servo": "Plug in the servo: signal, +5 V and ground.",
    "motor": "Wire the motor driver, then connect the motor straight to the driver's output terminals.",
}


def steps():
    out = []
    wires = d.wire_list()
    for i, (key, title, _) in enumerate(d.SECTIONS, start=1):
        slug = "%02d-%s" % (i, key)
        top = crop(slug + "-top")
        angled = crop(slug + "-iso")
        out += ["### Step %d - %s" % (i, title), "", STEP_TEXT[key], "",
                '<img src="%s" alt="Step %d, %s: top view" width="100%%">' % (top, i, title), ""]
        rows = [[w["module"] + " " + w["pin_name"], "`%s`" % w["hole_name"], w["colour_name"]]
                for w in wires if w["section"] == key]
        parts = [p for p in d.PARTS if p["on_board"] and p["section"] == key
                 and not p["ref"].startswith(("J", "W"))]
        links = [l for l in d.LINKS if l[5] == key]
        cuts = [h for h, s in d.CUTS if s == key]
        out += ["<details>", "<summary>Holes, cuts, links and angled view</summary>", ""]
        if parts:
            out += ["**Parts on the board**", "", table(["Part", "What", "Holes (pin: hole)"], [
                [p["ref"], p["value"], ", ".join("%s: `%s`" % (pin, " ".join(d.hole_name(h) for h in hs))
                                                 for pin, hs in p["holes"].items())] for p in parts]), ""]
        if cuts:
            out += ["**Cut the copper strip at:** " + ", ".join("`%s`" % c for c in cuts)
                    + " (copper side: column numbers mirror when you flip the board)", ""]
        if links:
            out += ["**Wire links**", "", table(["Link", "From", "To", "Colour"], [
                [r, "`%s`" % a, "`%s`" % b, d.COLOUR_NAMES[c]] for r, a, b, _, c, _ in links]), ""]
        if rows:
            out += ["**Wires**", "", table(["From", "Into hole", "Colour"], rows), ""]
        direct = [w for w in d.DIRECT_WIRES if w[5] == key]
        if direct:
            out += ["**Wires that do not touch the board**", "", table(["From", "To", "Colour"], [
                ["%s %s" % (a, d.pin_name(a, pa)), "%s %s" % (b, d.pin_name(b, pb)), d.COLOUR_NAMES[c]]
                for a, pa, b, pb, c, _ in direct]), ""]
        out += ['<img src="%s" alt="Step %d, %s: angled view" width="100%%">' % (angled, i, title), "",
                "KiCad file: [`build-steps/%s/`](build-steps/%s)" % (slug, slug), "", "</details>", ""]
    return "\n".join(out)


def readme():
    hero = crop("full-top", width=2000)
    angled = crop("full-iso", width=2000)
    under = crop("full-bottom", out="underside", width=1600, margin=0)
    uno = [[n, net, title] for _, _, n, net, _, sec in d.UNO_WIRES
           for key, title, _ in d.SECTIONS if key == sec]
    return f"""# Alien Simon Says - Stripboard Build

A complete, hand-solderable build of the **Alien Simon Says** memory game on a
160 x 100 mm stripboard, designed in **KiCad 10**: schematic, hole-accurate
board, 3D wiring views, step-by-step build guide, automated wiring checks and a
playable simulation.

![The complete game wired on stripboard, KiCad 3D view]({hero})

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
[game repository]({GAME}).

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

{table(["Uno pin", "Signal", "Circuit"], uno)}

## Build steps

![The same board seen at an angle]({angled})

**Reading hole names:** with the component side up and the long edge horizontal,
columns **1-60** run left to right and rows **A-AJ** top to bottom, so `AI12` is
row AI, column 12. Every row is one copper strip.

Each picture shows **only that step's wires**; parts from earlier steps stay on
your board. The full instructions, with meter checks after every step, are in
**[docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md)**.

{steps()}
### Copper side

Each track cut is a break in a copper strip at one hole; the build steps above list
the holes. The two thick wires reinforce the +5 V and load ground strips. Note that
column 1 is on the **right** from this side.

<img src="{under}" alt="Underside of the stripboard with track cuts and bus wires" width="100%">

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
the **full board's** copper strips, holes and cut markers, using the {len(d.CUTS)} track cuts
and wire links {d.LINKS[0][0]}-{d.LINKS[-1][0]} of this design. The boards in `build-steps/` do not use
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
git clone {GAME} alien-simon-says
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
- Follow the power limits and gates in the [game repository]({GAME}#safety-read-before-any-power).
"""


if __name__ == "__main__":
    text = readme()
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    total = sum(os.path.getsize(os.path.join(IMG, n)) for n in os.listdir(IMG))
    print("README.md written; %d pictures, %.1f MB" % (len(os.listdir(IMG)), total / 1e6))
