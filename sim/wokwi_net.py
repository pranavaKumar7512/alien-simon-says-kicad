"""Stripboard build tables -> Wokwi connections (shared by gen_wokwi.py and gen_step_sims.py).

Inputs are the build tables in ../docs (wires, links, part leads, track cuts if any).
Holes on one strip row are connected unless a cut separates them; links and
module-internal commons join pieces. Every simulator wire is derived from that
connectivity, so a wrong table row changes what the simulated circuit does.

build(steps, drop) can restrict the tables to some build steps and remove chosen
wires or links ("fault injection"). Not modelled: current, voltage drop, solder
quality, real part behaviour.
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"
ROWS = [chr(65 + i) for i in range(26)] + ["A" + chr(65 + i) for i in range(10)]
COLS = 60

# build-table pin number -> Wokwi pin
UNO = {"5": "5V", "6": "GND.1", "7": "GND.2", "9": "A0", "10": "A1", "11": "A2",
       "12": "A3", "13": "A4", "14": "A5", "17": "2", "18": "3", "19": "4",
       "20": "5", "21": "6", "22": "7", "23": "8", "24": "9", "25": "10",
       "26": "11", "27": "12"}
WOKWI = {("A1", k): "uno:" + v for k, v in UNO.items()}
for _ref, _colour in (("STR1", "red"), ("STR2", "green"), ("STR3", "blue"), ("STR4", "yellow")):
    for _pin, _name in (("1", "VDD"), ("2", "DIN"), ("3", "VSS")):
        WOKWI[(_ref, _pin)] = "neopixel-%s:%s" % (_colour, _name)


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
for _ref, _colour in (("SW1", "red"), ("SW2", "green"), ("SW3", "blue"), ("SW4", "yellow")):
    _map(_ref, "button-" + _colour, {"1": "1.l", "2": "2.l"})
_map("SW5", "button-start", {"1": "1.l", "2": "2.r"})
WOKWI[("SW5", "3")] = "led-start:A"

# direct_wires.csv has no step column: its section name gives the step
SECTION_STEP = {"power": 1, "sound": 2, "buttons": 3, "start": 4,
                "lcd": 5, "strips": 6, "servo": 7, "motor": 8}


def rows(name):
    with open(DOCS / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def split(hole):
    i = 0
    while hole[i].isalpha():
        i += 1
    return hole[:i], int(hole[i:])


def _step(row):
    return int(row["step"]) if "step" in row else SECTION_STEP[row["section"]]


def build(steps=None, drop=()):
    """Return (connections, part ids, device pins left unconnected).

    steps: iterable of build-step numbers to include (None = all).
    drop: names of wires/links to remove: "REF:PIN" is the wires.csv row with that
    from_ref and from_pin (e.g. "SW1:1"), "Wn" is a link (e.g. "W3").
    Parts come from the included steps' tables, never from surviving wires.
    """
    steps = set(range(1, 9)) if steps is None else set(steps)
    drop = set(drop)
    parent = {}  # fresh per call: steps must not leak into each other

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(a, b):
        parent[find(a)] = find(b)

    cuts = {split(r["hole"]) for r in rows("cuts.csv")}

    def node(hole):
        r, c = split(hole)
        assert r in ROWS and 1 <= c <= COLS and (r, c) not in cuts, "bad hole " + hole
        return ("strip", r, sum(1 for rr, cc in cuts if rr == r and cc < c))

    refs = set()
    used = set()
    for r in rows("links.csv"):
        if _step(r) in steps:
            if r["ref"] not in drop:
                join(node(r["hole_a"]), node(r["hole_b"]))
            else:
                used.add(r["ref"])
    for r in rows("parts.csv"):
        if _step(r) in steps:
            refs.add(r["ref"])
            join((r["ref"], r["pin"]), node(r["hole"]))
    for r in rows("wires.csv"):
        if _step(r) in steps:
            refs.add(r["from_ref"])
            name = "%s:%s" % (r["from_ref"], r["from_pin"])
            if name in drop:
                used.add(name)
                continue
            join((r["from_ref"], r["from_pin"]), node(r["to_hole"]))
    for r in rows("direct_wires.csv"):
        if _step(r) in steps:
            refs.update((r["from_ref"], r["to_ref"]))
            join((r["from_ref"], r["from_pin"]), (r["to_ref"], r["to_pin"]))
    unknown = drop - used
    assert not unknown, "no such wire or link in the included steps: %s" % sorted(unknown)
    refs.add("A1")
    # commons inside modules
    join(("A1", "6"), ("A1", "7"))
    if "U2" in refs:
        join(("U2", "1"), ("U2", "5"))

    keys = [k for k in WOKWI if k[0] in refs]
    groups = {}
    for key in keys:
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
    if "SW5" in refs:
        connections.append(["led-start:C", "button-start:2.r", "black", []])
    parts = {WOKWI[k].split(":")[0] for k in keys}
    if "SW5" in refs:
        parts.add("led-start")
    parts.add("uno")
    missing = sorted(WOKWI[k] for k in keys if k not in parent)
    return connections, parts, missing
