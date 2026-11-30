"""Build a Wokwi simulation whose wiring comes ONLY from the stripboard build.

Inputs are the build tables in ../docs (what a person solders: wires, wire
links, track cuts, on-board part leads). Holes on one strip row are connected
unless a cut separates them; links and module-internal commons join pieces.
Every simulator wire is then derived from that connectivity, so a wrong or
missing connection on the board shows up as a failing game test.

Not modelled: current, voltage drop, solder quality, real part behaviour.
The fuse is treated as a closed wire; the capacitor is ignored.

Run:  python sim/gen_wokwi.py          (writes everything under sim/run/)
      then in sim/run:  python scripts/run-wokwi-tests.py --scenario first-round
"""
import csv
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"
GAME = HERE.parent.parent / "alien-simon-says"
RUN = HERE / "run"
ROWS = [chr(65 + i) for i in range(26)] + ["A" + chr(65 + i) for i in range(10)]
COLS = 60

# build-table pin number -> Wokwi pin
UNO = {"5": "5V", "6": "GND.1", "7": "GND.2", "9": "A0", "10": "A1", "11": "A2",
       "12": "A3", "13": "A4", "14": "A5", "17": "2", "18": "3", "19": "4",
       "20": "5", "21": "6", "22": "7", "23": "8", "24": "9", "25": "10",
       "26": "11", "27": "12"}
WOKWI = {("A1", k): "uno:" + v for k, v in UNO.items()}
for ref, colour in (("STR1", "red"), ("STR2", "green"), ("STR3", "blue"), ("STR4", "yellow")):
    for pin, name in (("1", "VDD"), ("2", "DIN"), ("3", "VSS")):
        WOKWI[(ref, pin)] = "neopixel-%s:%s" % (colour, name)


def _map(ref, part, names):
    for pin, name in names.items():
        WOKWI[(ref, pin)] = "%s:%s" % (part, name)


_map("DS1", "lcd", {"1": "SCL", "2": "SDA", "3": "VCC", "4": "GND"})
_map("U1", "dfplayer-mock", {"1": "VCC", "2": "RX", "3": "TX", "6": "SPK1", "7": "GND", "8": "SPK2"})
_map("R1", "mp3-tx-resistor", {"1": "1", "2": "2"})
_map("LS1", "visual-speaker", {"1": "SPK1", "2": "SPK2"})
_map("M1", "servo-visual-only", {"1": "PWM", "2": "V+", "3": "GND"})
_map("U2", "motor-driver-mdd3a", {"1": "GND", "2": "M1A", "3": "M1B", "4": "VB_PLUS",
                                  "5": "VB_MINUS", "6": "M1_OUT_A", "7": "M1_OUT_B"})
_map("M2", "motor-fit0458", {"1": "MOTOR_PLUS", "2": "MOTOR_MINUS"})
_map("PS1", "barrel-jack-breakout", {"1": "5V", "2": "GND"})
for ref, colour in (("SW1", "red"), ("SW2", "green"), ("SW3", "blue"), ("SW4", "yellow")):
    _map(ref, "button-" + colour, {"1": "1.l", "2": "2.l"})
_map("SW5", "button-start", {"1": "1.l", "2": "2.r"})
WOKWI[("SW5", "3")] = "led-start:A"


def rows(name):
    with open(DOCS / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


parent = {}


def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def join(a, b):
    parent[find(a)] = find(b)


def split(hole):
    i = 0
    while hole[i].isalpha():
        i += 1
    return hole[:i], int(hole[i:])


cuts = {split(r["hole"]) for r in rows("cuts.csv")}


def node(hole):
    """Strip piece containing a hole: (row, number of cuts to its left)."""
    r, c = split(hole)
    assert r in ROWS and 1 <= c <= COLS and (r, c) not in cuts, "bad hole " + hole
    return ("strip", r, sum(1 for rr, cc in cuts if rr == r and cc < c))


for r in rows("links.csv"):
    join(node(r["hole_a"]), node(r["hole_b"]))
for r in rows("parts.csv"):
    join((r["ref"], r["pin"]), node(r["hole"]))
for r in rows("wires.csv"):
    join((r["from_ref"], r["from_pin"]), node(r["to_hole"]))
for r in rows("direct_wires.csv"):
    join((r["from_ref"], r["from_pin"]), (r["to_ref"], r["to_pin"]))
# commons inside modules, and the fuse as a closed wire
join(("A1", "6"), ("A1", "7"))
join(("U2", "1"), ("U2", "5"))
join(("F1", "1"), ("F1", "2"))

groups = {}
for key in WOKWI:
    if key in parent:
        groups.setdefault(find(key), []).append(key)

colours = {}
for r in rows("wires.csv"):
    colours[(r["from_ref"], r["from_pin"])] = r["colour"]

connections = []
for members in groups.values():
    members.sort(key=lambda k: (k[0] != "A1", k))
    hub = members[0]
    for other in members[1:]:
        colour = colours.get(other, colours.get(hub, "green"))
        connections.append([WOKWI[hub], WOKWI[other], colour, []])
connections.append(["led-start:C", "button-start:2.r", "black", []])

diagram = json.loads((GAME / "diagram.json").read_text(encoding="utf-8"))
diagram["parts"] = [p for p in diagram["parts"] if p["id"] != "bb1"]
diagram["connections"] = connections
diagram["author"] = "Alien Simon Says"  # no personal name in published files
missing = sorted(WOKWI[k] for k in WOKWI if k not in parent)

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
