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
import step_tests_text as stt  # noqa: E402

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
    "power": "Bring the barrel breakout's 5 V and ground wires to the board and run the Uno's 5 V "
             "and two ground wires. Row **A** is the +5 V strip, row **C** the load ground, row **AI** the logic ground. "
             "The two heavy bus wires under rows A and C go on **last**, after every other lead on those rows.",
    "sound": "Solder the 1 kOhm resistor and two wire links, then run four wires from the board to the DFPlayer "
             "beside it. Wire the speaker straight to the DFPlayer's two speaker pins.",
    "buttons": "Run two wires to each of the four 2-leg push buttons: one signal, one ground. No resistors. "
               "The buttons stay off the board, left to right Button 1 to 4.",
    "start": "Wire the ring-lit Start button: switch, shared common and ring light. No resistor on the light.",
    "lcd": "Run the long +5 V link to the bottom row, then wire the LCD's power and I2C lines.",
    "strips": "Wire the four LED strips: power, ground and one data line each. The strips are not chained.",
    "servo": "Wire the servo: signal, +5 V and ground.",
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
                "Test sketch: [`%s`](%s)" % (stt.sketch_name(i, key), stt.sketch_path(i, key)), "",
                '<img src="%s" alt="Step %d, %s: top view" width="100%%">' % (top, i, title), ""]
        rows = [[w["module"] + " " + w["pin_name"], "`%s`" % w["hole_name"], w["colour_name"]]
                for w in wires if w["section"] == key]
        parts = [p for p in d.PARTS if p["on_board"] and p["section"] == key
                 and not p["ref"].startswith(("J", "W"))]  # on this board: resistors only
        links = [l for l in d.LINKS if l[5] == key]
        cuts = [h for h, s in d.CUTS if s == key]
        summary = "Holes, cuts, links and angled view" if d.CUTS else "Holes, links and angled view"
        out += ["<details>", "<summary>%s</summary>" % summary, ""]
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
    cuts_line = "No track is cut." if not d.CUTS else "%d track cuts are needed." % len(d.CUTS)
    copper_text = ("No track cuts are needed." if not d.CUTS else
                   "Each track cut is a break in a copper strip at one hole; the build steps above "
                   "list the holes.")
    sf_cuts = "the %d track cuts and " % len(d.CUTS) if d.CUTS else ""
    sf_none = "" if d.CUTS else " This design has no track cuts, and StripForge adds none."
    view = ["Open `alien-simon-says.kicad_pro`, then the **PCB Editor**.",
            "Press **Alt+3** for the 3D viewer.",
            "In the viewer's Appearance settings turn on **Use board stackup colors** so the\n"
            "   board looks tan and the hole labels are readable."]
    if d.CUTS:
        view.append("To see the cut markers on the full board, show the **User.1** layer in the PCB\n"
                    "   Editor.")
    view.append("For one circuit at a time, open the boards in `build-steps/`.")
    view_steps = "\n".join("%d. %s" % (i, t) for i, t in enumerate(view, start=1))
    hero = crop("full-top", width=2000)
    angled = crop("full-iso", width=2000)
    under = crop("full-bottom", out="underside", width=1600, margin=0)
    uno = [[n, net, title] for _, _, n, net, _, sec in d.UNO_WIRES
           for key, title, _ in d.SECTIONS if key == sec]
    trows = [["%d %s" % (i, key), "`%s`" % stt.sketch_name(i, key),
              "USB only, supply unplugged" if stt.POWER[key] == "usb"
              else "isolate Uno jumpers for USB upload, then run on the supply, never on USB (procedure below)",
              stt.EXPECT[key], stt.SIM[key]]
             for i, (key, _, _) in enumerate(d.SECTIONS, start=1)]
    tests_section = f"""## Test each step

Every build step has a test sketch in [`step-tests/`](step-tests/README.md): upload it
after finishing that step, then compare with the expected result. One command runs the
offline wiring check for all {len(d.SECTIONS)} steps and then the simulation of each:

```sh
{stt.SINGLE_COMMAND}              # add --wiring-only for just the free offline check
```

{stt.QUOTA_NOTE} Current results, step by step: [step-tests/STATUS.md](step-tests/STATUS.md).

{table(["Step", "Sketch to upload", "How to run it", "What to expect", "Simulation"], trows)}

**Run safely.** USB and the 5 V supply are never connected together. With both unplugged,
disconnect the jumper at the Uno pin labelled 5V and every peripheral signal jumper at the
Uno header. The soldered board hole `A2` stays connected; analog A2 is a motor signal.
Connect USB and upload, then unplug USB. The sketch starts on USB, so keep signals disconnected.
With everything unpowered, refit the jumpers and check labels. Meter +5 V against both grounds
and follow the power gates before connecting the supply. Strips, servo and motor never run from
USB. The Serial Monitor cannot be used on the supply: read D13 and the LCD. Each step's README
has the details.

Nothing was tested on hardware. **Passing a test is not approval to power up.**

"""
    return f"""# Alien Simon Says - Stripboard Build

A **wiring-only** build of the **Alien Simon Says** memory game on a
160 x 100 mm stripboard, designed in **KiCad 10**: schematic, hole-accurate
board, 3D wiring views, step-by-step build guide, automated wiring checks and a
simulation project.

The board carries only wires, two bus wires, {len(d.LINKS)} wire links, one 1 kOhm resistor
and the holes where wires to the modules and switches are soldered.
{cuts_line} Every module and switch stays off the board.

![The complete game wired on stripboard, KiCad 3D view]({hero})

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
[game repository]({GAME}).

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

{table(["Uno pin", "Signal", "Circuit"], uno)}

## Build steps

![The same board seen at an angle]({angled})

**Reading hole names:** with the component side up and the long edge horizontal,
columns **1-60** run left to right and rows **A-AJ** top to bottom, so `AI12` is
row AI, column 12. Every row is one copper strip.

Each picture shows **only that step's wires**; wires from earlier steps stay on
your board. The full instructions, with meter checks after every step, are in
**[docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md)**.

{steps()}
### Copper side

{copper_text} The two thick wires reinforce the +5 V and load
ground strips. Note that column 1 is on the **right** from this side.

<img src="{under}" alt="Underside of the stripboard with the bus wires" width="100%">

{tests_section}## View it in KiCad

{view_steps}

The schematic is `alien-simon-says.kicad_sch`
([PDF](out/schematic.pdf)).

## StripForge

[StripForge](https://github.com/SomerledDesign/StripForge) is a KiCad plugin for
stripboard, still in beta (this project is tested with version 0.3.0). It builds the
**full board** and each of the **{len(d.SECTIONS)} step boards** in `build-steps/` (copper strips and
holes, using {sf_cuts}wire links {d.LINKS[0][0]}-{d.LINKS[-1][0]} of this design).{sf_none}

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
`gen_stripforge.py`, which draws and checks the full board and the {len(d.SECTIONS)} step boards. To repeat only that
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
- Follow the power limits and gates in the [game repository]({GAME}#safety-read-before-any-power).
"""


if __name__ == "__main__":
    text = readme()
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    total = sum(os.path.getsize(os.path.join(IMG, n)) for n in os.listdir(IMG))
    print("README.md written; %d pictures, %.1f MB" % (len(os.listdir(IMG)), total / 1e6))
