"""Stripboard PCB (full build + one board per section), project files and the
DRC reports. Everything is derived from design.py.

One command, from anywhere:
  "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/gen_pcb.py
Every board's strips, holes and cut markers are drawn by the StripForge KiCad
plugin (gen_stripforge.py), which must be installed. Exit code is non-zero if a
StripForge build or either DRC (with schematic parity) of the full board fails.
"""

import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pcbnew                           # noqa: E402
import design as d                      # noqa: E402
import gen_footprints as fpl            # noqa: E402
import gen_stripforge                   # noqa: E402
from gen_footprints import mm, vec      # noqa: E402

PROJ = fpl.PROJ
KICLI = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")
SCH = os.path.join(PROJ, d.PROJECT + ".kicad_sch")
WORK = os.path.join(PROJ, "out", "work-layout")
LINK_TRACK = 0.25                       # default track width in the project files
TAN_MASK, TAN_CORE = "#BD8A48F0", "#9C7038FF"

# Rules that mean nothing on a hand-wired stripboard (reported to the user).
IGNORED_RULES = {}


def page(x, y):
    return vec(d.BOARD_ORIGIN[0] + x, d.BOARD_ORIGIN[1] + y)


# --------------------------------------------------------------------------
# schematic nets
# --------------------------------------------------------------------------
def parse_sexpr(text):
    stack = [[]]
    for tok in re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        elif tok.startswith('"'):
            stack[-1].append(re.sub(r"\\(.)", r"\1", tok[1:-1]))
        else:
            stack[-1].append(tok)
    return stack[0][0]


def child(node, key):
    return next((c for c in node[1:] if isinstance(c, list) and c and c[0] == key), None)


def children(node, key):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == key]


def schematic_data():
    """({(ref, pin): net name}, {ref: description}) from the schematic netlist,
    checked to be the same partition as design.py. Falls back to design names."""
    names = {(p["ref"], pin): net for p in d.PARTS for pin, net in p["pins"].items() if net}
    desc = {}
    if not os.path.exists(SCH):
        return names, desc, "no schematic: design.py net names used"
    os.makedirs(WORK, exist_ok=True)
    out = os.path.join(WORK, "sch.net")
    subprocess.run([KICLI, "sch", "export", "netlist", "-o", out, SCH], check=True,
                   capture_output=True)
    with open(out, encoding="utf-8") as f:
        tree = parse_sexpr(f.read())
    for comp in children(child(tree, "components"), "comp"):
        ref = child(comp, "ref")[1]
        node = child(comp, "description")
        desc[ref] = node[1] if node and len(node) > 1 else ""
    sch = {}
    for net in children(child(tree, "nets"), "net"):
        name = child(net, "name")[1]
        for n in children(net, "node"):
            sch[(child(n, "ref")[1], child(n, "pin")[1])] = name
    on_board = {p["ref"] for p in d.PARTS if p["on_board"]}
    missing = [k for k in names if k[0] in on_board and k not in sch]
    if missing:
        return names, desc, "schematic is not up to date (missing %s)" % missing[:5]
    mapping = {}
    for key, net in names.items():
        if key[0] in on_board:
            assert mapping.setdefault(net, sch[key]) == sch[key], \
                "schematic splits design net %s at %s.%s" % (net, *key)
    assert len(set(mapping.values())) == len(mapping), "schematic joins two design nets"
    merged = {k: mapping.get(v, v) for k, v in names.items()}
    for key, name in sch.items():
        if key[0] in on_board and key not in merged:
            merged[key] = name              # "unconnected-(...)" pins
    return merged, desc, "net names from the schematic netlist"


# --------------------------------------------------------------------------
# copper model
# --------------------------------------------------------------------------
class Copper:
    """Strip segments and their nets for one board (a subset of parts/cuts)."""

    def __init__(self, parts, cuts, nets):
        self.cuts = {d.hole(h) for h, _ in cuts}
        self.segments = []
        for r in range(d.ROWS):
            start = None
            for c in range(1, d.COLS + 2):
                blocked = c > d.COLS or (c, r) in self.cuts
                if not blocked and start is None:
                    start = c
                if blocked and start is not None:
                    self.segments.append((r, start, c - 1))
                    start = None
        self.seg_of = {(c, r): i for i, (r, a, b) in enumerate(self.segments)
                       for c in range(a, b + 1)}
        parent = list(range(len(self.segments)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for p in parts:
            if p["symbol"] == "alien:Wire_Link":
                a, b = p["holes"]["1"][0], p["holes"]["2"][0]
                parent[find(self.seg_of[a])] = find(self.seg_of[b])
        group_net, floating = {}, []
        for p in parts:
            for pin, holes in p["holes"].items():
                for h in holes:
                    assert h in self.seg_of, "lead in a cut hole " + d.hole_name(h)
                    g = find(self.seg_of[h])
                    if p["pins"][pin]:
                        net = nets[(p["ref"], pin)]
                        assert group_net.setdefault(g, net) == net, "short " + d.hole_name(h)
                    else:
                        floating.append((g, h))
        for g, h in floating:
            assert g not in group_net, "unused pin on a live strip: " + d.hole_name(h)
        self.nets = {i: group_net[find(i)] for i in range(len(self.segments))
                     if find(i) in group_net}


# --------------------------------------------------------------------------
# board
# --------------------------------------------------------------------------
def line(board, a, b, layer, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(page(*a))
    s.SetEnd(page(*b))
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    board.Add(s)


def text(board, string, x, y, layer, size=1.3, thick=0.22):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(string)
    t.SetLayer(layer)
    t.SetTextSize(vec(size * 0.85, size))
    t.SetTextThickness(mm(thick))
    t.SetMirrored(layer == pcbnew.B_SilkS)
    t.SetPosition(page(x, y))
    board.Add(t)


def coordinates(board):
    """Column numbers along top and bottom, row letters along left and right,
    on both faces. Neighbouring numbers are staggered so they stay readable."""
    for layer in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        for c in range(1, d.COLS + 1):
            x = d.hole_xy((c, 0))[0]
            near = 3.45 if c % 2 else 1.45
            text(board, str(c), x, near, layer)
            text(board, str(c), x, d.BOARD_H - near, layer)
        for r, letters in enumerate(d.ROW_LETTERS):
            y = d.hole_xy((1, r))[1]
            text(board, letters, 2.0, y, layer)
            text(board, letters, d.BOARD_W - 2.0, y, layer)


def place(board, name, ref, value, x, y, rot=0):
    fp = pcbnew.FootprintLoad(fpl.LIB, name)
    assert fp is not None, "missing footprint " + name
    fp = fp.Duplicate(False)            # fresh UUIDs for every instance
    fp = pcbnew.Cast_to_FOOTPRINT(fp) if not isinstance(fp, pcbnew.FOOTPRINT) else fp
    fp.SetFPID(pcbnew.LIB_ID("alien", name))
    fp.SetReference(ref)
    fp.SetValue(value)
    board.Add(fp)
    fp.SetPosition(page(x, y))
    if rot:
        fp.SetOrientationDegrees(rot)
    return fp


def build_board(path, parts, cuts, modules, overlay, suffix, nets, desc, title,
                pad_filter=None):
    pcbnew.KIID.SeedGenerator(sum(map(ord, suffix)) + 7)
    board = pcbnew.BOARD()
    netinfo = {}

    def net(name):
        if name not in netinfo:
            netinfo[name] = pcbnew.NETINFO_ITEM(board, name)
            board.Add(netinfo[name])
        return netinfo[name]

    copper = Copper(parts, cuts, nets)
    corners = [(0, 0), (d.BOARD_W, 0), (d.BOARD_W, d.BOARD_H), (0, d.BOARD_H)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        line(board, a, b, pcbnew.Edge_Cuts)
    coordinates(board)

    for p in parts:
        ox, oy = d.hole_xy(fpl.origin_hole(d.parts_by_ref()[p["ref"]]))
        fp = place(board, fpl.short_name(p["footprint"]), p["ref"], p["value"], ox, oy)
        fp.SetPath(pcbnew.KIID_PATH("/" + d.sym_uuid(p["ref"])))
        fp.SetSheetname("/")
        fp.SetSheetfile(d.PROJECT + ".kicad_sch")
        fp.SetField("Datasheet", "")
        fp.SetField("Description", desc.get(p["ref"], p["desc"]))
        for field in fp.GetFields():
            field.SetVisible(False)
        fp.SetDNP(bool(p["dnp"]))
        keep = pad_filter(p) if pad_filter else None
        for pad in list(fp.Pads()):
            pin = pad.GetNumber()
            if keep is not None and pin not in keep:
                fp.Remove(pad)
                continue
            if (p["ref"], pin) in nets:
                pad.SetNet(net(nets[(p["ref"], pin)]))

    # Holes, strips (B.Cu) and cut markers are drawn afterwards by StripForge
    # (gen_stripforge.py), which accepts no other copper tracks. Here only the
    # mask openings that make the copper visible: one per piece, used or not.
    pcbnew.KIID.SeedGenerator(sum(map(ord, suffix)) + 9000)
    for r, a, b in copper.segments:
        (x1, y), (x2, _) = d.hole_xy((a, r)), d.hole_xy((b, r))
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(page(x1 - d.PAD_DIA / 2, y - d.STRIP_WIDTH / 2))
        s.SetEnd(page(x2 + d.PAD_DIA / 2, y + d.STRIP_WIDTH / 2))
        s.SetLayer(pcbnew.B_Mask)
        s.SetFilled(True)
        s.SetWidth(0)
        board.Add(s)

    mods = d.modules_by_ref()
    for ref in modules:
        m = mods[ref]
        place(board, "MOD_" + ref, "MOD_" + ref, m["label"], *m["at"], rot=m["rot"])
    place(board, "Overlay_" + overlay, "WIRES", "wiring overlay " + overlay, 0, 0)

    tb = board.GetTitleBlock()
    tb.SetTitle(title)
    tb.SetDate(d.DATE)
    tb.SetRevision(d.REVISION)
    tb.SetCompany(d.COMPANY)
    pcbnew.SaveBoard(path, board)
    finish_file(path)
    return board


STACKUP = """(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "Black"))
			(layer "F.Mask" (type "Top Solder Mask") (color "{mask}") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (color "{core}") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "{mask}") (thickness 0.01))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "Black"))
			(copper_finish "None")
			(dielectric_constraints no)
		)""".format(mask=TAN_MASK, core=TAN_CORE)


def finish_file(path):
    """Set the page size and the tan phenolic stackup (no pcbnew API for it)."""
    with open(path, encoding="utf-8") as f:
        s = f.read()
    s, n = re.subn(r'\(paper "[^"]*"\)', '(paper "%s")' % d.PCB_PAGE, s, count=1)
    assert n == 1, "no paper entry"
    start = s.find("(stackup")
    if start >= 0:
        depth, i = 0, start
        while True:
            depth += {"(": 1, ")": -1}.get(s[i], 0)
            i += 1
            if depth == 0:
                break
        s = s[:start] + STACKUP + s[i:]
    else:
        s, n = re.subn(r"\(setup", "(setup\n\t\t" + STACKUP, s, count=1)
        assert n == 1, "no setup section"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def write_project(pcb_path):
    pro = pcb_path[:-len("pcb")] + "pro"
    data = {}
    if os.path.exists(pro):
        with open(pro, encoding="utf-8") as f:
            data = json.load(f)
    ds = data.setdefault("board", {}).setdefault("design_settings", {})
    ds.setdefault("meta", {"version": 2})
    ds.setdefault("rules", {}).update({
        "min_clearance": 0.2, "min_track_width": 0.2, "min_hole_clearance": 0.25,
        "min_copper_edge_clearance": 0.5, "min_text_height": 0.8,
        "min_text_thickness": 0.08})
    ds.setdefault("rule_severities", {}).update(IGNORED_RULES)
    ns = data.setdefault("net_settings", {})
    classes = ns.setdefault("classes", [{"name": "Default"}])
    ns.setdefault("meta", {"version": 5})
    classes[0].update({"clearance": 0.2, "track_width": LINK_TRACK})
    data.setdefault("meta", {})["filename"] = os.path.basename(pro)
    data["meta"].setdefault("version", 3)
    with open(pro, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")


def main():
    gen_stripforge.plugin_dir()     # stop before writing anything if it is missing
    fpl.build()
    nets, desc, source = schematic_data()
    print("nets:", source)
    on_board = [p for p in d.PARTS if p["on_board"]]
    pcb = os.path.join(PROJ, d.PROJECT + ".kicad_pcb")
    board = build_board(pcb, on_board, d.CUTS, [m["ref"] for m in d.MODULES], "all",
                        "all", nets, desc, d.TITLE)
    write_project(pcb)
    copper = Copper(on_board, d.CUTS, nets)
    assert copper.segments == d.segments() and set(copper.nets) == set(d.segment_nets())
    print("full board:", len(board.GetFootprints()), "footprints,",
          len(board.GetTracks()), "tracks")

    for folder, key in gen_stripforge.step_boards():
        out = os.path.join(PROJ, "build-steps", folder)
        os.makedirs(out, exist_ok=True)
        wires = [w for w in d.WIRES if w[5] == key]
        land = {}
        for w in wires:
            land.setdefault(w[2], set()).add(w[3])
        # a link's strip may get its net from a Uno wire soldered in an earlier
        # step: keep that J1 landing pad, or StripForge drops the link
        j1 = d.parts_by_ref()["J1"]
        for _, a, b, net, _, section in d.LINKS:
            if section == key:
                rows = {d.hole(a)[1], d.hole(b)[1]}
                for pin, holes in j1["holes"].items():
                    if j1["pins"][pin] == net and holes[0][1] in rows:
                        land.setdefault("J1", set()).add(pin)
        parts = [p for p in on_board if p["section"] == key and p["ref"] != "J1"
                 or p["ref"] in land]

        def keep(p, key=key, land=land):
            if not p["ref"].startswith("J"):
                return None
            if p["ref"] == "J1" or p["section"] != key:
                return land.get(p["ref"], set())
            return None

        trimmed = []
        for p in parts:
            k = keep(p)
            if k is not None:
                p = dict(p, pins={n: v for n, v in p["pins"].items() if n in k},
                         holes={n: v for n, v in p["holes"].items() if n in k})
            trimmed.append(p)
        involved = {w[0] for w in wires}
        for w in d.DIRECT_WIRES:
            if w[5] == key:
                involved.update((w[0], w[2]))
        title = next(s[1] for s in d.SECTIONS if s[0] == key)
        path = os.path.join(out, folder + ".kicad_pcb")
        # footprints keep their origin even when pads are trimmed
        build_board(path, parts, [c for c in d.CUTS if c[1] == key],
                    [m["ref"] for m in d.MODULES if m["ref"] in involved], key, key,
                    nets, desc, "%s - step %s: %s" % (d.TITLE, folder[:2], title),
                    pad_filter=keep)
        with open(path, encoding="utf-8") as f:
            s = f.read()
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s.replace("${KIPRJMOD}/3d/", "${KIPRJMOD}/../../3d/"))
        write_project(path)
        fpl.write_fp_lib_table(out, "${KIPRJMOD}/../../lib/alien.pretty")
        print("step", folder, len(trimmed), "parts,", sorted(involved))

    print("ignored DRC rules:", IGNORED_RULES or "none added")
    return gen_stripforge.build()


if __name__ == "__main__":
    sys.exit(main())
