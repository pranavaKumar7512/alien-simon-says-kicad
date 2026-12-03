"""Generate the per-step Wokwi projects in ../step-tests/NN-name/.

For each build step N it writes, from the docs/ build tables only (connectivity
shared with gen_wokwi.py through wokwi_net.py):
  diagram.json        "upto":  steps 1..N, the bench after step N
  diagram-alone.json  "alone": power step (1) plus step N, plus any earlier-step part
                      the step's sketch needs to run (ALONE_EXTRA), wired exactly as
                      in the build tables
  wokwi.toml          firmware paths of that step's sketch + the project's chips
It never touches sketches, scenarios or READMEs.

Run:  python sim/gen_step_sims.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wokwi_net  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GAME = ROOT.parent / "alien-simon-says"
STEP_TESTS = ROOT / "step-tests"
CHIPS = ("grove-jhd1804", "dfplayer-mock", "visual-speaker", "barrel-jack-breakout",
         "mdd3a-board-visual", "fit0458-motor-visual")


def step_names():
    """{1: '01-power', ...} from build-steps/."""
    return {int(p.name[:2]): p.name for p in sorted((ROOT / "build-steps").iterdir())
            if p.is_dir() and p.name[:2].isdigit()}


def sketch_name(folder):
    """'03-buttons' -> 'step_03_buttons' (sketch folder and .ino share this name)."""
    return "step_" + folder.replace("-", "_")


# Earlier-step parts a step's sketch needs in its "alone" diagram, as
# {step: (earlier step, refs, Uno pins)}: only that earlier step's table rows whose
# from_ref is one of refs, or that run from one of the listed Uno (A1) pins, are added.
# Step 08's sketch waits for GO from play button 1 (SW1, Uno pin 21 = D6, step 03).
ALONE_EXTRA = {8: (3, ("SW1",), ("21",))}


def alone_steps(step):
    """Build steps whose tables the "alone" diagram reads (power, the step, any extra)."""
    extra = ALONE_EXTRA.get(step)
    return {1, step} | ({extra[0]} if extra else set())


def net(step, mode, drop=()):
    """(connections, part ids, unconnected pins) for a step's diagram. mode: 'upto' or 'alone'.

    Raises AssertionError if a dropped wire/link is not in this diagram's tables."""
    if mode == "upto":
        return wokwi_net.build(range(1, step + 1), drop)
    extra = ALONE_EXTRA.get(step)
    if not extra:
        return wokwi_net.build({1, step}, drop)
    extra_step, refs, uno_pins = extra
    original = wokwi_net.rows

    def keep(r):
        if wokwi_net._step(r) != extra_step:
            return True
        if "from_ref" not in r:
            return False
        return r["from_ref"] in refs or (r["from_ref"] == "A1" and r["from_pin"] in uno_pins)

    wokwi_net.rows = lambda name: [r for r in original(name) if keep(r)]
    try:
        return wokwi_net.build(alone_steps(step), drop)
    finally:
        wokwi_net.rows = original


def diagram(step, mode, drop=()):
    """Wokwi diagram dict for a step. mode: 'upto' or 'alone'."""
    connections, parts, _missing = net(step, mode, drop)
    base = json.loads((GAME / "diagram.json").read_text(encoding="utf-8"))
    base["parts"] = [p for p in base["parts"] if p["id"] in parts]
    assert {p["id"] for p in base["parts"]} == parts, "part missing from the game diagram"
    base["connections"] = connections
    base["author"] = "Alien Simon Says"  # no personal name in published files
    return base


def diagram_text(step, mode, drop=()):
    return json.dumps(diagram(step, mode, drop), indent=2) + "\n"


def toml_text(folder):
    s = sketch_name(folder)
    out = ['[wokwi]', 'version = 1',
           'firmware = "build/%s.ino.hex"' % s,
           'elf = "build/%s.ino.elf"' % s, ""]
    for chip in CHIPS:
        out += ["[[chip]]", 'name = "%s"' % chip,
                'binary = "../../wokwi/chips/%s.chip.wasm"' % chip, ""]
    return "\n".join(out)


def main():
    for step, folder in step_names().items():
        d = STEP_TESTS / folder
        d.mkdir(parents=True, exist_ok=True)
        (d / "diagram.json").write_text(diagram_text(step, "upto"), encoding="utf-8", newline="\n")
        (d / "diagram-alone.json").write_text(diagram_text(step, "alone"), encoding="utf-8", newline="\n")
        (d / "wokwi.toml").write_text(toml_text(folder), encoding="utf-8", newline="\n")
        n_up = len(diagram(step, "upto")["connections"])
        n_alone = len(diagram(step, "alone")["connections"])
        print("%s: upto %d connections, alone %d connections" % (folder, n_up, n_alone))


if __name__ == "__main__":
    main()
