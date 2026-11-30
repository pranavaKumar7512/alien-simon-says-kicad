"""Independent check that the hand-wired stripboard build is electrically right.

Does NOT import design.py. Inputs: the wiring tables in docs/, the schematic
netlist (only for part pin names), the firmware (expected connections) and, when
present, the .kicad_pcb (copper geometry). Only what a person would solder is
simulated: stripboard strips, cuts, links, wires, part leads and the connections
inside the modules.

Run with KiCad's Python:
  python.exe scripts/verify_build.py            # check docs/ (and the PCB)
  python.exe scripts/verify_build.py --selftest # inject faults into copies
"""

import argparse
import contextlib
import copy
import csv
import io
import math
import re
import sys
from itertools import combinations
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_firmware as vf  # noqa: E402  (independent of design.py)

PROJ = vf.PROJ
WORK = PROJ / "out" / "work-check"

# Board model: 60 x 36 stripboard, rows A..AJ, centred on 160 x 100 mm.
COLS, ROWS, PITCH = 60, 36, 2.54
BOARD_W, BOARD_H = 160.0, 100.0
X0 = (BOARD_W - (COLS - 1) * PITCH) / 2
Y0 = (BOARD_H - (ROWS - 1) * PITCH) / 2
ROW_NAMES = [chr(65 + i) for i in range(26)] + ["A" + chr(65 + i) for i in range(10)]

HEADERS = {
    "wires": "step,section,from_ref,from_name,from_pin,to_hole,net,colour",
    "direct_wires": "section,from_ref,from_pin,to_ref,to_pin,net,colour",
    "links": "step,section,ref,hole_a,hole_b,net,colour",
    "cuts": "step,section,hole",
    "parts": "step,section,ref,value,pin,hole,net",
}


def hole(name):
    m = re.fullmatch(r"([A-Z]{1,2})(\d+)", name.strip())
    if not m or m.group(1) not in ROW_NAMES or not 1 <= int(m.group(2)) <= COLS:
        raise ValueError("bad hole name %r" % name)
    return (int(m.group(2)), ROW_NAMES.index(m.group(1)))


def hname(h):
    return "%s%d" % (ROW_NAMES[h[1]], h[0])


def hole_xy(h):
    return (X0 + (h[0] - 1) * PITCH, Y0 + h[1] * PITCH)


def load_docs(folder):
    docs = {}
    for key, header in HEADERS.items():
        path = Path(folder) / (key + ".csv")
        if not path.exists():
            return None, "missing %s" % path
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        if not rows or ",".join(rows[0]) != header:
            return None, "%s header is %r, expected %r" % (path.name, rows[:1], header)
        docs[key] = [dict(zip(rows[0], r)) for r in rows[1:] if r]
    return docs, ""


class Union:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def join(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def board_model(docs, internals, links=True):
    """Union-find over holes ("h", col, row) and device pins ("p", ref, pin)."""
    u = Union()
    cuts = {hole(r["hole"]) for r in docs["cuts"]}
    for r in range(ROWS):
        for c in range(1, COLS + 1):
            u.find(("h", c, r))
            if c > 1 and (c, r) not in cuts and (c - 1, r) not in cuts:
                u.join(("h", c, r), ("h", c - 1, r))
    for ln in docs["links"] if links else []:
        u.join(("h",) + hole(ln["hole_a"]), ("h",) + hole(ln["hole_b"]))
    for w in docs["wires"]:
        u.join(("p", w["from_ref"], w["from_pin"]), ("h",) + hole(w["to_hole"]))
    for w in docs["direct_wires"]:
        u.join(("p", w["from_ref"], w["from_pin"]), ("p", w["to_ref"], w["to_pin"]))
    for p in docs["parts"]:
        u.join(("p", p["ref"], p["pin"]), ("h",) + hole(p["hole"]))
    for a, b in internals:
        u.join(a, b)
    return u


class Devices:
    """Device pins and the connections inside modules, from netlist pin names."""

    def __init__(self, nl):
        self.nl = nl
        self.kind = {r: vf.kind_of(c) for r, c in nl.comps.items()}
        self.refs = {}
        for r, k in sorted(self.kind.items()):
            if k not in vf.PASS_THROUGH and k != "mechanical":
                self.refs.setdefault(k, []).append(r)
        self.pins = [("p", r, p) for k, rs in self.refs.items() for r in rs
                     for p in sorted(nl.comps[r]["pins"])]

    def only(self, kind):
        refs = self.refs.get(kind, [])
        if len(refs) != 1:
            sys.exit("ERROR: expected one %s in the netlist, found %s" % (kind, refs))
        return refs[0]

    def pin(self, ref, name):
        found = sorted(p for p, n in self.nl.comps[ref]["pins"].items() if n == name)
        if not found:
            sys.exit("ERROR: %s has no pin named %s" % (ref, name))
        return ("p", ref, found[0])

    def label(self, t):
        _, ref, p = t
        name = self.nl.comps.get(ref, {}).get("pins", {}).get(p, "?")
        return "%s.%s(%s)" % (ref, name or p, p)

    def internals(self, uno_syms):
        out = []

        def common(ref, pins):
            out.extend((("p", ref, pins[0]), ("p", ref, q)) for q in pins[1:])

        a = self.only("uno")
        common(a, sorted(n for n, nm in uno_syms.items() if nm == "GND"))
        for ardu in ("A4", "A5"):  # duplicated on the digital header
            common(a, vf.arduino_numbers(uno_syms, ardu))
        d = self.only("driver")
        common(d, [self.pin(d, "GND")[2], self.pin(d, "VB-")[2]])
        common(self.only("dfplayer"), [vf.DFPLAYER_GND, vf.DFPLAYER_GND2])
        return out


def expected_nets(dev, fw, uno_syms, u):
    """[(label, [terminals])]. Two-terminal parts with free orientation are
    oriented by the component the build actually connects them to."""
    uno = dev.only("uno")

    def A(ardu):
        return ("p", uno, vf.arduino_numbers(uno_syms, ardu)[0])

    def P(kind, name):
        return dev.pin(dev.only(kind), name)

    def either(ref, anchor, pins=("1", "2")):
        """(pin connected to anchor, other pin)"""
        a, b = [("p", ref, p) for p in pins]
        return (b, a) if u.find(b) == u.find(anchor) else (a, b)

    nets, five, gnd = [], [("p", uno, "5")], []
    gnd += [("p", uno, n) for n, nm in sorted(uno_syms.items()) if nm == "GND"]
    switches = {}
    for r in dev.refs.get("switch", []):
        m = re.search(r"(\d)", dev.nl.comps[r]["value"])
        if m:
            switches[int(m.group(1))] = r
    for i, ardu in enumerate(fw["buttons"][:4], 1):
        if i not in switches:
            sys.exit("ERROR: no switch for BUTTON %d" % i)
        sig, ret = either(switches[i], A(ardu))
        nets.append(("BUTTON %d (%s)" % (i, ardu), [A(ardu), sig]))
        gnd.append(ret)
    nets.append(("START switch", [A(fw["buttons"][4]), P("start", "SW")]))
    nets.append(("START LED", [A(fw["START_LED_PIN"]), P("start", "LED+")]))
    gnd.append(P("start", "COM"))
    for colour, ardu in fw["strips"]:
        ref = next((r for r in dev.refs.get("strip", [])
                    if colour in dev.nl.comps[r]["value"].upper()), None)
        if not ref:
            sys.exit("ERROR: no %s strip" % colour)
        nets.append(("%s strip data" % colour, [A(ardu), dev.pin(ref, "DIN")]))
        five.append(dev.pin(ref, "5V"))
        gnd.append(dev.pin(ref, "GND"))
    df = dev.only("dfplayer")
    res = dev.only("resistor")
    r_tx, r_rx = either(res, A(fw["MP3_TX_PIN"]))
    nets.append(("D%s to resistor" % fw["MP3_TX_PIN"], [A(fw["MP3_TX_PIN"]), r_tx]))
    nets.append(("resistor to DFPlayer RX", [r_rx, dev.pin(df, "RX")]))
    nets.append(("DFPlayer TX to D%s" % fw["MP3_RX_PIN"], [dev.pin(df, "TX"), A(fw["MP3_RX_PIN"])]))
    sp = dev.only("speaker")
    s1, s2 = either(sp, dev.pin(df, "SPK1"))
    nets.append(("speaker lead on SPK1", [dev.pin(df, "SPK1"), s1]))
    nets.append(("speaker lead on SPK2", [dev.pin(df, "SPK2"), s2]))
    five.append(dev.pin(df, "VCC"))
    gnd += [("p", df, vf.DFPLAYER_GND), ("p", df, vf.DFPLAYER_GND2)]
    nets.append(("servo signal", [A(fw["SERVO_PIN"]), P("servo", "PWM")]))
    five.append(P("servo", "V+"))
    gnd.append(P("servo", "GND"))
    nets.append(("motor M1A", [A(fw["MOTOR_M1A_PIN"]), P("driver", "M1A")]))
    nets.append(("motor M1B", [A(fw["MOTOR_M1B_PIN"]), P("driver", "M1B")]))
    five.append(P("driver", "VB+"))
    gnd += [P("driver", "GND"), P("driver", "VB-")]
    m = dev.only("motor")
    ma, mb = either(m, P("driver", "M1_OUT_A"))
    nets.append(("motor lead A", [P("driver", "M1_OUT_A"), ma]))
    nets.append(("motor lead B", [P("driver", "M1_OUT_B"), mb]))
    nets.append(("LCD SDA", [A("A4"), P("lcd", "SDA")] +
                 [("p", uno, n) for n in vf.arduino_numbers(uno_syms, "A4")[1:]]))
    nets.append(("LCD SCL", [A("A5"), P("lcd", "SCL")] +
                 [("p", uno, n) for n in vf.arduino_numbers(uno_syms, "A5")[1:]]))
    five.append(P("lcd", "VCC"))
    gnd.append(P("lcd", "GND"))
    five.append(P("barrel", "5V"))
    gnd.append(P("barrel", "GND"))
    nets.append(("+5V", five))
    nets.append(("ground", gnd))
    return nets


def check_electrical(docs, dev, fw, uno_syms):
    check = vf.check
    print("\n== wiring tables ==")
    bad = []
    for key, pairs in (("wires", [("from_ref", "from_pin")]), ("parts", [("ref", "pin")]),
                       ("direct_wires", [("from_ref", "from_pin"), ("to_ref", "to_pin")])):
        for row in docs[key]:
            for r, p in pairs:
                if row[p] not in dev.nl.comps.get(row[r], {}).get("pins", {}):
                    bad.append("%s %s.%s" % (key, row[r], row[p]))
    check(not bad, "every table pin exists on a schematic part", ", ".join(bad[:8]))

    cuts = [hole(r["hole"]) for r in docs["cuts"]]
    leads = [(hole(p["hole"]), "%s.%s" % (p["ref"], p["pin"])) for p in docs["parts"]]
    leads += [(hole(ln[k]), ln["ref"]) for ln in docs["links"] for k in ("hole_a", "hole_b")]
    leads += [(hole(w["to_hole"]), "wire %s.%s" % (w["from_ref"], w["from_pin"])) for w in docs["wires"]]
    seen, double = {}, []
    for h, who in leads:
        if h in seen:
            double.append("%s: %s and %s" % (hname(h), seen[h], who))
        seen[h] = who
    in_cut = ["%s: %s" % (hname(h), who) for h, who in leads if h in set(cuts)]
    check(not in_cut, "no lead or wire sits in a cut hole (%d leads, %d cuts)" % (len(leads), len(cuts)),
          ", ".join(in_cut[:8]))
    check(not double, "no two things share one hole", ", ".join(double[:8]))
    check(len(cuts) == len(set(cuts)), "no cut is listed twice")

    internals = dev.internals(uno_syms)
    u = board_model(docs, internals)
    nets = expected_nets(dev, fw, uno_syms, u)

    print("\n== firmware connections, end to end ==")
    group = {}
    for label, terms in nets:
        roots = {}
        for t in terms:
            group[t] = label
            roots.setdefault(u.find(t), []).append(dev.label(t))
        check(len(roots) == 1, "%s: %d pins connected" % (label, len(terms)),
              " | ".join(" ".join(v) for v in roots.values()))

    print("\n== unintended connections ==")
    shorts = []
    for a, b in combinations(dev.pins, 2):
        if u.find(a) == u.find(b) and (group.get(a) is None or group.get(a) != group.get(b)):
            shorts.append("%s~%s" % (dev.label(a), dev.label(b)))
    check(not shorts, "no unintended connection between any two of %d device pins" % len(dev.pins),
          "%d pairs, e.g. %s" % (len(shorts), ", ".join(shorts[:6])))
    ground = {u.find(t) for t in dict(nets)["ground"]}
    touch = [dev.label(t) for t in dict(nets)["+5V"] if u.find(t) in ground]
    check(not touch, "+5V never touches a ground", ", ".join(touch[:6]))
    uno = dev.only("uno")
    signals = {}
    for a in fw["buttons"] + [fw[k] for k in ("SERVO_PIN", "START_LED_PIN", "MOTOR_M1A_PIN",
                                               "MOTOR_M1B_PIN", "MP3_RX_PIN", "MP3_TX_PIN")] \
            + [p for _, p in fw["strips"]] + ["A4", "A5"]:
        signals[a] = u.find(("p", uno, vf.arduino_numbers(uno_syms, a)[0]))
    check(len(set(signals.values())) == len(signals),
          "all %d Uno signal pins are in separate components" % len(signals))
    r = dev.only("resistor")
    check(u.find(("p", r, "1")) != u.find(("p", r, "2")), "resistor leads are not bridged")
    check(vf.ohms(dev.nl.comps[r]["value"]) == 1000, "series resistor is 1 kOhm")
    extra = [x for k in ("fuse", "capacitor") for x in dev.refs.get(k, [])]
    check(not extra, "the build has no fuse and no capacitor", ", ".join(extra))

    print("\n== two grounds on the board (module internals removed) ==")
    bare = board_model(docs, [])
    load_refs = [("barrel", "GND"), ("servo", "GND"), ("driver", "VB-")]
    load = [dev.pin(dev.only(k), n) for k, n in load_refs]
    load += [dev.pin(r, "GND") for r in dev.refs.get("strip", [])]
    logic = [dev.pin(dev.only(k), n) for k, n in (("lcd", "GND"), ("start", "COM"), ("driver", "GND"))]
    logic.append(("p", dev.only("dfplayer"), vf.DFPLAYER_GND))
    # each button's return pin is whichever of its two legs is not the signal
    signal_pins = {t for label, terms in nets if label.startswith("BUTTON ") for t in terms}
    logic += [("p", r, p) for r in dev.refs.get("switch", []) for p in ("1", "2")
              if ("p", r, p) not in signal_pins]
    uno_gnd = [("p", uno, n) for n, nm in uno_syms.items() if nm == "GND"]
    roots = []
    for name, terms in (("load", load), ("logic", logic)):
        rs = {bare.find(t) for t in terms}
        check(len(rs) == 1, "%s ground is one piece of board wiring" % name, "%d pieces" % len(rs))
        check(any(bare.find(t) in rs for t in uno_gnd), "%s ground has its own Uno GND wire" % name)
        roots.append(rs)
    check(not (roots[0] & roots[1]), "the board itself never joins load ground and logic ground")

    print("\n== net labels in the tables ==")
    wrong = []
    for key, r, p in (("wires", "from_ref", "from_pin"), ("parts", "ref", "pin"),
                      ("direct_wires", "from_ref", "from_pin"), ("direct_wires", "to_ref", "to_pin")):
        for row in docs[key]:
            want = dev.nl.net(row[r], row[p]) or ""
            if row["net"].strip().replace("None", "") != want:
                wrong.append("%s %s.%s says %r, schematic %r" % (key, row[r], row[p], row["net"], want))
    check(not wrong, "table net names match the schematic", "; ".join(wrong[:5]))
    labels = {}
    for key, cols in (("wires", ["to_hole"]), ("parts", ["hole"]), ("links", ["hole_a", "hole_b"])):
        for row in docs[key]:
            if row["net"] and row["net"] != "None":
                for c in cols:
                    labels.setdefault(bare.find(("h",) + hole(row[c])), set()).add(row["net"])
    mixed = [sorted(v) for v in labels.values() if len(v) > 1]
    names = [n for v in labels.values() for n in v]
    split = sorted({n for n in names if names.count(n) > 1})
    check(not mixed, "no board copper group carries two net names", str(mixed))
    check(not split, "no net name is split over two board copper groups", str(split))


# ------------------------------------------------------------ physical checks
def rect_dist(p, box):
    dx = max(box[0] - p[0], 0, p[0] - box[2])
    dy = max(box[1] - p[1], 0, p[1] - box[3])
    return math.hypot(dx, dy)


def check_physical(docs, dev):
    """Bodies (sizes from the task brief) versus holes that need soldering."""
    print("\n== bodies and links ==")
    other = sorted({p["ref"] for p in docs["parts"] if dev.kind.get(p["ref"]) != "resistor"})
    vf.check(not other, "wiring only: nothing but the series resistor is soldered on the board",
             ", ".join(other))
    parts = {}
    for p in docs["parts"]:
        parts.setdefault(p["ref"], []).append(hole(p["hole"]))
    bodies = {}
    for ref, holes in parts.items():
        xs, ys = zip(*[hole_xy(h) for h in holes])
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        if dev.kind.get(ref) != "resistor":
            continue                      # already reported above
        vertical = (max(ys) - min(ys)) >= (max(xs) - min(xs))
        w, h = (2.5, 6.3) if vertical else (6.3, 2.5)
        bodies[ref] = ("rect", (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 0)

    def dist(body, pt):
        return rect_dist(pt, body[1])

    used = [(hole(w["to_hole"]), "wire from %s.%s" % (w["from_ref"], w["from_pin"]), None)
            for w in docs["wires"]]
    used += [(hole(ln[k]), "link " + ln["ref"], ln["ref"]) for ln in docs["links"]
             for k in ("hole_a", "hole_b")]
    used += [(h, "lead of " + r, r) for r, hs in parts.items() for h in hs]
    covered = ["%s (%s) under %s" % (hname(h), who, ref) for h, who, own in used
               for ref, body in sorted(bodies.items())
               if own != ref and dist(body, hole_xy(h)) < 0.9]
    vf.check(not covered, "no part body covers a hole that another lead or wire needs",
             "; ".join(covered))
    clash = []
    for (a, x), (b, y) in combinations(sorted(bodies.items()), 2):
        if x[1][0] < y[1][2] and y[1][0] < x[1][2] and x[1][1] < y[1][3] and y[1][1] < x[1][3]:
            clash.append("%s/%s" % (a, b))
    vf.check(not clash, "no two part bodies overlap", ", ".join(clash))
    over, cells = [], {}
    taken = {h: who for h, who, _ in used}
    for ln in docs["links"]:
        a, b = hole(ln["hole_a"]), hole(ln["hole_b"])
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for i in range(0, 4 * n + 1):
            t = i / (4.0 * n) if n else 0
            pa, pb = hole_xy(a), hole_xy(b)
            pt = (pa[0] + t * (pb[0] - pa[0]), pa[1] + t * (pb[1] - pa[1]))
            for ref, body in bodies.items():
                if dist(body, pt) < 0.5:
                    over.append("%s runs under %s" % (ln["ref"], ref))
            for h, who in taken.items():
                if h not in (a, b) and math.dist(pt, hole_xy(h)) < 0.9:
                    over.append("%s passes over %s (%s)" % (ln["ref"], hname(h), who))
            cell = (round((pt[0] - X0) / PITCH * 2), round((pt[1] - Y0) / PITCH * 2))
            if cells.setdefault(cell, ln["ref"]) != ln["ref"]:
                over.append("%s crosses %s" % (ln["ref"], cells[cell]))
    over = sorted(set(over))
    vf.check(not over, "links cross no body, used hole or other link", "; ".join(over[:10]))


# ------------------------------------------------------------ PCB copper check
def seg_point(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def seg_seg(a, b, c, d):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return 0.0
    return min(seg_point(a, c, d), seg_point(b, c, d), seg_point(c, a, b), seg_point(d, a, b))


def read_copper(board):
    """Copper items as capsules: dict(layers, a, b, r, ref, num). Board-local mm."""
    import pcbnew

    edges = board.GetBoardEdgesBoundingBox()
    shapes = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    pts = []
    for d in shapes:
        box = d.GetBoundingBox()
        w = d.GetWidth() / 2
        pts += [(box.GetLeft() + w, box.GetTop() + w), (box.GetRight() - w, box.GetBottom() - w)]
    if pts:
        ox, oy = min(p[0] for p in pts), min(p[1] for p in pts)
        size = (pcbnew.ToMM(max(p[0] for p in pts) - ox), pcbnew.ToMM(max(p[1] for p in pts) - oy))
    else:
        ox, oy, size = edges.GetLeft(), edges.GetTop(), (0, 0)
    ox, oy = pcbnew.ToMM(int(ox)), pcbnew.ToMM(int(oy))

    def pt(v):
        return (pcbnew.ToMM(v.x) - ox, pcbnew.ToMM(v.y) - oy)

    items, other = [], []
    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            p = pt(t.GetPosition())
            items.append(dict(layers={F, B}, a=p, b=p, r=pcbnew.ToMM(t.GetWidth(F)) / 2,
                              ref=None, num="", net=t.GetNetname()))
            continue
        w = pcbnew.ToMM(t.GetWidth()) / 2
        path = [t.GetStart(), t.GetEnd()]
        if isinstance(t, pcbnew.PCB_ARC):
            path = [t.GetStart(), t.GetMid(), t.GetEnd()]
        for a, b in zip(path, path[1:]):
            items.append(dict(layers={t.GetLayer()}, a=pt(a), b=pt(b), r=w, ref=None, num="",
                              net=t.GetNetname()))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            layers = {l for l in (F, B) if pad.IsOnLayer(l)}
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or not layers:
                continue
            size_mm = pad.GetBoundingBox()
            w, h = pcbnew.ToMM(size_mm.GetWidth()), pcbnew.ToMM(size_mm.GetHeight())
            c = pt(pad.GetPosition())
            r = min(w, h) / 2
            d = (max(w, h) / 2 - r)
            a = (c[0] - d, c[1]) if w >= h else (c[0], c[1] - d)
            b = (c[0] + d, c[1]) if w >= h else (c[0], c[1] + d)
            items.append(dict(layers=layers, a=a, b=b, r=r, ref=fp.GetReference(),
                              num=pad.GetNumber(), c=c, net=pad.GetNetname()))
        for g in fp.GraphicalItems():
            if g.GetLayer() in (F, B):
                other.append("copper drawing in %s" % fp.GetReference())
    other += ["copper drawing on the board" for d in board.GetDrawings() if d.GetLayer() in (F, B)]
    other += ["copper zone" for z in board.Zones() if not z.GetIsRuleArea()]
    return items, other, size


def connect(items, layer=None):
    """Union-find of touching copper (optionally one layer only)."""
    u = Union()
    use = [i for i, it in enumerate(items) if layer is None or layer in it["layers"]]
    box = {}
    for i in use:
        it = items[i]
        u.find(i)
        box[i] = (min(it["a"][0], it["b"][0]) - it["r"], min(it["a"][1], it["b"][1]) - it["r"],
                  max(it["a"][0], it["b"][0]) + it["r"], max(it["a"][1], it["b"][1]) + it["r"])
    order = sorted(use, key=lambda i: box[i][0])
    for n, i in enumerate(order):
        for j in order[n + 1:]:
            if box[j][0] > box[i][2]:
                break
            if box[j][1] > box[i][3] or box[i][1] > box[j][3]:
                continue
            x, y = items[i], items[j]
            share = x["layers"] & y["layers"]
            if layer is not None:
                share = share & {layer}
            if share and seg_seg(x["a"], x["b"], y["a"], y["b"]) < x["r"] + y["r"] - 1e-4:
                u.join(i, j)
    return u, use


def check_pcb(board, docs):
    import pcbnew

    check = vf.check
    items, other, size = read_copper(board)
    print("copper items: %d" % len(items))
    check(abs(size[0] - BOARD_W) < 0.2 and abs(size[1] - BOARD_H) < 0.2,
          "board outline is %g x %g mm" % (BOARD_W, BOARD_H), str(size))
    check(not other, "copper consists of pads, tracks and vias only", ", ".join(sorted(set(other))[:5]))
    pads = [it for it in items if it["ref"] is not None]

    def at(h, p):
        return math.dist(p, hole_xy(h)) < 0.05

    missing = ["%s.%s@%s" % (r["ref"], r["pin"], r["hole"]) for r in docs["parts"]
               if not any(i["ref"] == r["ref"] and i["num"] == r["pin"] and at(hole(r["hole"]), i["c"])
                          for i in pads)]
    for ln in docs["links"]:
        for k in ("hole_a", "hole_b"):
            if not any(i["ref"] == ln["ref"] and at(hole(ln[k]), i["c"]) for i in pads):
                missing.append("%s@%s" % (ln["ref"], ln[k]))
    missing += ["wire@%s" % w["to_hole"] for w in docs["wires"]
                if not any(at(hole(w["to_hole"]), i["c"]) for i in pads)]
    check(not missing, "every lead, link end and wire hole has its pad at the right position",
          ", ".join(missing[:8]))

    used = {hole(r["hole"]) for r in docs["parts"]}
    used |= {hole(ln[k]) for ln in docs["links"] for k in ("hole_a", "hole_b")}
    used |= {hole(w["to_hole"]) for w in docs["wires"]}
    off, count = [], {}
    for i in pads:
        c, r = (i["c"][0] - X0) / PITCH + 1, (i["c"][1] - Y0) / PITCH
        h = (int(round(c)), int(round(r)))
        if abs(c - h[0]) > 0.02 or abs(r - h[1]) > 0.02:
            off.append("%s.%s" % (i["ref"], i["num"]))
        else:
            count.setdefault(h, []).append("%s.%s" % (i["ref"], i["num"]))
    check(not off, "every copper pad sits on the 2.54 mm hole grid", ", ".join(off[:8]))
    twice = ["%s: %s" % (hname(h), v) for h, v in count.items() if len(v) > 1 and h in used]
    check(not twice, "no used hole has two pads", "; ".join(twice[:5]))
    cuts = {hole(r["hole"]) for r in docs["cuts"]}
    check(not (cuts & set(count)), "no pad at a cut hole", str([hname(h) for h in cuts & set(count)]))

    everything, _ = connect(items)
    bcu, buse = connect(items, pcbnew.B_Cu)
    named = {}
    for i, it in enumerate(items):
        if it["net"] and not it["net"].startswith("unconnected-"):
            named.setdefault(everything.find(i), set()).add(it["net"])
    mixed = [sorted(v) for v in named.values() if len(v) > 1]
    check(not mixed, "no piece of touching copper carries two net names", str(mixed[:5]))

    def groups(u, use, h, reach=0.3):
        p = hole_xy(h)
        return {u.find(i) for i in use if seg_point(p, items[i]["a"], items[i]["b"]) < max(reach, items[i]["r"] - 0.05)}

    allidx = list(range(len(items)))
    hole_groups = {h: groups(everything, allidx, h, 0.3) for h in used}
    # a pad hole: take the copper of the pads in that hole
    for h in used:
        mine = {everything.find(i) for i, it in enumerate(items)
                if it["ref"] is not None and at(h, it["c"])}
        if mine:
            hole_groups[h] = mine
    bare = {k: [] for k in ("cuts", "wires", "parts", "links", "direct_wires")}
    bare["cuts"] = docs["cuts"]
    model = board_model(dict(bare, links=docs["links"]), [])
    strips_only = board_model(bare, [])
    # copper plus soldered links must equal the model
    soldered = Union()
    for h, gs in hole_groups.items():
        for g in gs:
            soldered.join(("h",) + h, ("c", g))
        soldered.find(("h",) + h)
    for ln in docs["links"]:
        soldered.join(("h",) + hole(ln["hole_a"]), ("h",) + hole(ln["hole_b"]))
    opens, shorts = [], []
    for a, b in combinations(sorted(used, key=lambda h: (h[1], h[0])), 2):
        want = model.find(("h",) + a) == model.find(("h",) + b)
        have = soldered.find(("h",) + a) == soldered.find(("h",) + b)
        copper = bool(hole_groups[a] & hole_groups[b])
        if want and not have:
            opens.append("%s-%s" % (hname(a), hname(b)))
        if not want and (have or copper):
            shorts.append("%s-%s" % (hname(a), hname(b)))
    check(not opens, "PCB copper + links connects every pair the model connects (%d used holes)" % len(used),
          "%d opens, e.g. %s" % (len(opens), ", ".join(opens[:8])))
    check(not shorts, "PCB copper connects no pair the model keeps apart",
          "%d shorts, e.g. %s" % (len(shorts), ", ".join(shorts[:8])))
    gaps = []
    for a, b in combinations(sorted(used, key=lambda h: (h[1], h[0])), 2):
        if strips_only.find(("h",) + a) == strips_only.find(("h",) + b):
            if not (groups(bcu, buse, a) & groups(bcu, buse, b)):
                gaps.append("%s-%s" % (hname(a), hname(b)))
    check(not gaps, "every used strip piece is continuous copper on B.Cu",
          "%d gaps, e.g. %s" % (len(gaps), ", ".join(gaps[:8])))
    in_links = sum(1 for ln in docs["links"]
                   if hole_groups[hole(ln["hole_a"])] & hole_groups[hole(ln["hole_b"])])
    print("note  %d of %d links are also drawn as copper" % (in_links, len(docs["links"])))
    bridged = []
    for c, r in sorted(cuts):
        if groups(bcu, buse, (c, r), 0.6):
            bridged.append("%s has copper" % hname((c, r)))
        if 1 < c < COLS:
            left, right = (c - 1, r), (c + 1, r)
            if (groups(bcu, buse, left) & groups(bcu, buse, right)):
                bridged.append("%s bridged" % hname((c, r)))
    check(not bridged, "no B.Cu copper lies on or bridges any of the %d cuts" % len(cuts),
          ", ".join(bridged[:8]))


# ------------------------------------------------------------ fault injection
def run_quiet(func, *args):
    saved = list(vf.results)
    vf.results.clear()
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            func(*args)
        except (SystemExit, ValueError) as e:
            vf.results.append(False)
            print("FAIL  %s" % e)
    failed = vf.results.count(False)
    vf.results[:] = saved
    return failed, [l for l in out.getvalue().splitlines() if l.startswith("FAIL")]


def write_docs(docs, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for key, header in HEADERS.items():
        with (folder / (key + ".csv")).open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, header.split(","))
            w.writeheader()
            w.writerows(docs[key])


def doc_faults(docs):
    """(name, mutated copy) for every single omission plus typical mistakes."""
    for key, label in (("cuts", "hole"), ("links", "ref"), ("wires", "to_hole"),
                       ("direct_wires", "from_ref")):
        for i, row in enumerate(docs[key]):
            d = copy.deepcopy(docs)
            del d[key][i]
            yield "omit %s %s #%d" % (key, row[label], i + 1), d

    def variant(name, edit):
        d = copy.deepcopy(docs)
        edit(d)
        return name, d

    def shift(d, i, dr):
        c, r = hole(d["wires"][i]["to_hole"])
        d["wires"][i]["to_hole"] = hname((c, r + dr))

    signal = [i for i, w in enumerate(docs["wires"]) if w["net"].startswith("NEO")]
    yield variant("wire one row off", lambda d: shift(d, signal[0], 1))

    def swap(d):
        a = d["wires"][signal[0]]
        b = next(d["wires"][i] for i in signal if d["wires"][i]["net"] != a["net"])
        a["to_hole"], b["to_hole"] = b["to_hole"], a["to_hole"]
    yield variant("two data wires swapped", swap)
    yield variant("link between +5V row A and ground row C", lambda d: d["links"].append(
        dict(step="1", section="x", ref="WX", hole_a="A40", hole_b="C40", net="+5V", colour="")))
    def cut_at(h):
        return lambda d: d["cuts"].append(dict(step="1", section="x", hole=h))

    if docs["cuts"]:
        yield variant("part lead moved into a cut",
                      lambda d: d["parts"][0].update(hole=d["cuts"][0]["hole"]))
    yield variant("cut under a part lead", cut_at(docs["parts"][0]["hole"]))
    # an unwanted cut between two wires of one row splits a live strip
    rows = {}
    for w in docs["wires"]:
        c, r = hole(w["to_hole"])
        rows.setdefault(r, set()).add(c)
    used = {hole(w["to_hole"]) for w in docs["wires"]} | {hole(p["hole"]) for p in docs["parts"]}
    used |= {hole(ln[k]) for ln in docs["links"] for k in ("hole_a", "hole_b")}
    r, cols = next((r, sorted(c)) for r, c in sorted(rows.items()) if max(c) - min(c) > 1)
    free = next(c for c in range(cols[0] + 1, cols[-1]) if (c, r) not in used)
    yield variant("unwanted cut in a live strip", cut_at(hname((free, r))))
    yield variant("fuse added back", lambda d: d["parts"].append(
        dict(step="1", section="x", ref="F9", value="fuse", pin="1", hole="A40", net="+5V")))
    yield variant("two things in one hole",
                  lambda d: d["parts"][0].update(hole=d["wires"][0]["to_hole"]))


def pin_partition(docs, dev, uno_syms):
    """Which device pins end up connected: equal partitions behave identically."""
    u = board_model(docs, dev.internals(uno_syms))
    groups = {}
    for t in dev.pins:
        groups.setdefault(u.find(t), []).append(t)
    return sorted(sorted(g) for g in groups.values())


def selftest(docs, dev, fw, uno_syms, pcb):
    total = caught = 0
    folder = WORK / "faults"
    base, lines = run_quiet(check_electrical, docs, dev, fw, uno_syms)
    if base:
        print("selftest needs a passing build first:\n" + "\n".join(lines))
        return False
    healthy = pin_partition(docs, dev, uno_syms)
    harmless = []
    for name, bad in doc_faults(docs):
        if name.startswith("omit cuts") and pin_partition(bad, dev, uno_syms) == healthy:
            harmless.append(name)  # reported, not counted as a fault
            continue
        write_docs(bad, folder / "docs")  # round-trip through a real copy on disk
        loaded, err = load_docs(folder / "docs")
        failed, _ = run_quiet(check_electrical, loaded, dev, fw, uno_syms)
        total += 1
        caught += failed > 0
        if not failed:
            print("MISSED  %s" % name)
    for name in harmless:
        print("note    %s has no electrical effect" % name)
    print("table faults : %d of %d caught" % (caught, total))
    ok = caught == total
    bad = copy.deepcopy(docs)  # a wire hole underneath the resistor body
    res = [hole(p["hole"]) for p in docs["parts"] if p["ref"] == dev.only("resistor")]
    mid = ((res[0][0] + res[1][0]) // 2, (res[0][1] + res[1][1]) // 2)
    bad["wires"][0]["to_hole"] = hname(mid)
    hit = run_quiet(check_physical, bad, dev)[0] > 0
    print("%-7s physical fault: wire hole under a part body" % ("caught" if hit else "MISSED"))
    ok = ok and hit
    bad = copy.deepcopy(docs)  # a module soldered on the board after all
    bad["parts"].append(dict(bad["parts"][0], ref=dev.only("dfplayer"), hole="A30"))
    hit = run_quiet(check_physical, bad, dev)[0] > 0
    print("%-7s physical fault: a module soldered on the board" % ("caught" if hit else "MISSED"))
    ok = ok and hit
    if pcb:
        import pcbnew
        if run_quiet(check_pcb, pcbnew.LoadBoard(str(pcb)), docs)[0]:
            print("PCB self-test skipped: the unmodified board does not pass")
            return False
        # a board with cuts: bridge one. Without cuts: break a strip, and check
        # a listed cut that still has copper is reported.
        cut = hole(docs["cuts"][0]["hole"]) if docs["cuts"] else None
        broken = hole(next(w["to_hole"] for w in docs["wires"] if hole(w["to_hole"])[1] == 0))
        n_ok = n = 0
        names = ["strip removed", "rows shorted"]
        names += ["cut bridged"] if cut else ["strip broken", "cut listed but not made"]
        for name in names:
            board = pcbnew.LoadBoard(str(pcb))
            edges = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
            ox = min(d.GetBoundingBox().GetLeft() + d.GetWidth() / 2 for d in edges)
            oy = min(d.GetBoundingBox().GetTop() + d.GetWidth() / 2 for d in edges)

            def v(h):
                x, y = hole_xy(h)
                return pcbnew.VECTOR2I(int(ox) + pcbnew.FromMM(x), int(oy) + pcbnew.FromMM(y))

            def add(a, b):
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(v(a))
                t.SetEnd(v(b))
                t.SetLayer(pcbnew.B_Cu)
                t.SetWidth(pcbnew.FromMM(1.0))
                board.Add(t)

            if name == "strip removed":
                row0 = v((1, 0)).y  # row A carries +5V
                for t in list(board.GetTracks()):
                    if t.GetLayer() == pcbnew.B_Cu and abs(t.GetStart().y - row0) < 1000 \
                            and abs(t.GetEnd().y - row0) < 1000:
                        board.RemoveNative(t)
            elif name == "strip broken":
                row0 = v((1, 0)).y
                left, right = v((broken[0], 0)).x, v((broken[0] + 1, 0)).x
                for t in list(board.GetTracks()):
                    if t.GetLayer() == pcbnew.B_Cu and abs(t.GetStart().y - row0) < 1000 \
                            and abs(t.GetEnd().y - row0) < 1000 \
                            and min(t.GetStart().x, t.GetEnd().x) >= left - 1000 \
                            and max(t.GetStart().x, t.GetEnd().x) <= right + 1000:
                        board.RemoveNative(t)
            elif name == "cut bridged":
                add((cut[0] - 1, cut[1]), (cut[0] + 1, cut[1]))
            elif name == "rows shorted":
                add((40, 0), (40, 2))
            target = folder / (name.replace(" ", "_") + ".kicad_pcb")
            pcbnew.SaveBoard(str(target), board)
            against = docs
            if name == "cut listed but not made":
                against = copy.deepcopy(docs)
                against["cuts"].append(dict(step="1", section="x", hole="A30"))
            failed, lines = run_quiet(check_pcb, pcbnew.LoadBoard(str(target)), against)
            n += 1
            n_ok += failed > 0
            print("%-7s PCB fault: %s (%d failing checks)" % ("caught" if failed else "MISSED", name, failed))
        print("PCB faults   : %d of %d caught" % (n_ok, n))
        ok = ok and n_ok == n
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--docs", default=str(PROJ / "docs"))
    ap.add_argument("--netlist", help="use this netlist instead of exporting one")
    ap.add_argument("--pcb", default=str(PROJ / "alien-simon-says.kicad_pcb"))
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    path = Path(args.netlist) if args.netlist else vf.export_netlist()
    dev = Devices(vf.Netlist(path))
    fw, uno_syms = vf.parse_firmware(), vf.uno_symbol_pins()
    docs, err = load_docs(args.docs)
    if docs is None:
        print("NOT VERIFIED: %s" % err)
        sys.exit(2)
    pcb = Path(args.pcb) if Path(args.pcb).exists() else None
    if args.selftest:
        sys.exit(0 if selftest(docs, dev, fw, uno_syms, pcb) else 1)
    check_electrical(docs, dev, fw, uno_syms)
    check_physical(docs, dev)
    print("\n== PCB copper ==")
    if pcb:
        import pcbnew
        check_pcb(pcbnew.LoadBoard(str(pcb)), docs)
    else:
        print("NOT VERIFIED: no PCB file at %s" % args.pcb)
    failed = vf.results.count(False)
    print("\nSUMMARY: %d passed, %d failed -> %s%s"
          % (vf.results.count(True), failed, "FAIL" if failed else "PASS",
             "" if pcb else " (PCB not checked)"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
