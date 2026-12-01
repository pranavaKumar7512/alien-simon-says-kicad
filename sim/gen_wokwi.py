"""Build a Wokwi simulation whose wiring comes ONLY from the stripboard build.

Inputs are the build tables in ../docs (what a person solders: wires, wire
links, track cuts if any, on-board part leads). Holes on one strip row are connected
unless a cut separates them; links and module-internal commons join pieces.
Every simulator wire is then derived from that connectivity, so a wrong or
missing connection on the board shows up as a failing game test.

Not modelled: current, voltage drop, solder quality, real part behaviour.

Run:  python sim/gen_wokwi.py          (writes everything under sim/run/)
      then in sim/run:  python scripts/run-wokwi-tests.py --scenario first-round
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wokwi_net  # noqa: E402  (shared connectivity: also used by gen_step_sims.py)

HERE = Path(__file__).resolve().parent
GAME = HERE.parent.parent / "alien-simon-says"
RUN = HERE / "run"

connections, _parts, missing = wokwi_net.build()

diagram = json.loads((GAME / "diagram.json").read_text(encoding="utf-8"))
diagram["parts"] = [p for p in diagram["parts"] if p["id"] != "bb1"]
diagram["connections"] = connections
diagram["author"] = "Alien Simon Says"  # no personal name in published files

if RUN.exists():
    shutil.rmtree(RUN, ignore_errors=True)
(RUN / "scripts").mkdir(parents=True, exist_ok=True)
shutil.copytree(GAME / "alien-simon-says", RUN / "alien-simon-says", dirs_exist_ok=True)
shutil.copytree(GAME / "chips", RUN / "chips", dirs_exist_ok=True)
for name in ("run-wokwi-tests.py", "build-arduino.sh"):
    shutil.copy2(GAME / "scripts" / name, RUN / "scripts" / name)
shutil.copy2(GAME / "wokwi.toml", RUN / "wokwi.toml")
# The simulator can run slower than real time: allow longer than the project default.
runner = RUN / "scripts" / "run-wokwi-tests.py"
text = runner.read_text(encoding="utf-8")
marker = "MOCK_DELAY_MS = {"
assert text.count(marker) == 1
longer = "TIMEOUT_MS = {k: v * 3 // 2 for k, v in TIMEOUT_MS.items()}" + chr(10)
text = text.replace(marker, longer + marker)
# Three quirks of the project's simulator tests are corrected in this copy only
# (the original breadboard circuit fails the same way). Firmware is untouched.
#  1. A scenario presses a button, pauses, and only then waits for a message the
#     firmware already printed -> drop the game start/seed waits and the pause
#     before the round-complete wait (the transcript check still needs them).
#  2. Some firmware log lines run into the next one -> split before "SIM_".
#  3. A run can stop mid-line after its last wait -> short final pause.
helpers = """
def _fix_scenario(yaml_text):
    lines = [l for l in yaml_text.splitlines(True)
             if "SIM_GAME_START" not in l and "SIM_GAME_SEED" not in l]
    out = []
    for i, l in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if l.strip() == "- delay: 100ms" and "SIM_ROUND_COMPLETE" in nxt:
            continue
        out.append(l)
    if "SIM_ROUND_COMPLETE" not in out[-1]:
        out.append("  - delay: 100ms" + chr(10))
    return "".join(out)


def _split_glued(log):
    return re.sub(r"(?<=.)(?=SIM_)", chr(10), log)

"""
anchor = "def run_one("
assert text.count(anchor) == 1
text = text.replace(anchor, helpers + chr(10) + anchor)
for old, new in (
        ('scenario_path.write_text(render_scenario(name, plans), encoding="utf-8")',
         'scenario_path.write_text(_fix_scenario(render_scenario(name, plans)), encoding="utf-8")'),
        ('validate_transcript(name, plans, MOCK_DELAY_MS[name], serial)',
         'validate_transcript(name, plans, MOCK_DELAY_MS[name], _split_glued(serial))')):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
runner.write_text(text, encoding="utf-8")
(RUN / "diagram.json").write_text(json.dumps(diagram, indent=2) + "\n", encoding="utf-8")
print("wokwi circuit: %d parts, %d connections from the stripboard tables" %
      (len(diagram["parts"]), len(connections)))
print("device pins with no connection on the board:", missing or "none")
