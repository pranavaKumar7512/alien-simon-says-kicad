"""Generate PROJ/3d/*.wrl (all models except stripboard_*.wrl) from design.py.

Run from anywhere:
  "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/gen_3d.py
Writes one model per design.MODULES entry, one per on-board part model, and the
wiring overlay wires_<section>.wrl + wires_all.wrl. Routes and tag positions are
computed once for the whole build and reused in every section view. Prints the
checks and exits non-zero on a failed model, anchor or tag check.
"""

import math
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import design as d                      # noqa: E402
import vrml_boards                      # noqa: E402
import vrml_labels as L                 # noqa: E402
import vrml_modules                     # noqa: E402
import vrml_route                       # noqa: E402
import vrml_wires as W                  # noqa: E402
from vrml_core import Mesh, UNIT, TABLE  # noqa: E402

OUT = os.path.join(HERE, "..", "3d")
MAX_MODEL = 1500 * 1000
MODULE_Z = 40.0
EXIT_MARGIN = 1.6

parts = d.parts_by_ref()
modules = d.modules_by_ref()


# ---------------------------------------------------------------- models
def build_module(mod):
    mesh = Mesh()
    name = mod["model"]
    strip = re.match(r"strip_(\w+)\.wrl$", name)
    if strip:
        rgb = {s[1].lower(): s[-1] for s in d.STRIPS}[strip.group(1)]
        vrml_modules.strip(mesh, d, mod, rgb)
    elif name == "uno_r3.wrl":
        vrml_boards.uno_r3(mesh, d, mod)
    else:
        getattr(vrml_modules, name[:-4])(mesh, d, mod)
    return mesh


def world_rect(mod, bbox):
    pts = [d.rotate(x, y, mod["rot"]) for x in (bbox[0], bbox[3])
           for y in (bbox[1], bbox[4])]
    ax, ay = mod["at"]
    return (ax + min(p[0] for p in pts), ay + min(p[1] for p in pts),
            ax + max(p[0] for p in pts), ay + max(p[1] for p in pts))


def top_under(mesh, mod, rect):
    """Highest model surface inside a world rectangle."""
    ax, ay = mod["at"]
    top = TABLE
    for _, faces in mesh.groups.values():
        for f in faces:
            pts = [d.rotate(x, -y, mod["rot"]) for x, y, _ in f]
            r = (ax + min(p[0] for p in pts), ay + min(p[1] for p in pts),
                 ax + max(p[0] for p in pts), ay + max(p[1] for p in pts))
            if L.overlap(r, rect):
                top = max(top, max(q[2] for q in f))
    return top


def anchor_gap(mesh, anchor):
    """Distance from an anchor to the nearest face bounding box of a model."""
    x, y, z = anchor[:3]
    best = 1e9
    for _, faces in mesh.groups.values():
        for f in faces:
            lo = [min(c) for c in zip(*f)]
            hi = [max(c) for c in zip(*f)]
            gap = [max(lo[i] - v, 0.0, v - hi[i]) for i, v in enumerate((x, -y, z))]
            best = min(best, math.hypot(*gap))
    return best


def file_bbox(path):
    lo, hi = [1e9] * 3, [-1e9] * 3
    with open(path) as fh:
        for block in re.findall(r"point \[(.*?)\]", fh.read(), re.S):
            for trip in block.split(","):
                x, y, z = (float(c) * UNIT for c in trip.split())
                for i, c in enumerate((x, -y, z)):
                    lo[i], hi[i] = min(lo[i], c), max(hi[i], c)
    return lo + hi


def write(mesh, name, limit=None, max_bytes=MAX_MODEL, note=""):
    path = os.path.join(OUT, name)
    mesh.write(path, name)
    size = os.path.getsize(path)
    box, disk = mesh.bbox(), file_bbox(path)
    ok = all(abs(a - b) < 0.01 for a, b in zip(box, disk)) and size < max_bytes
    if limit:
        ok &= all(box[i] >= limit[i] - 0.02 for i in (0, 1, 2)) and \
            all(box[i] <= limit[i] + 0.02 for i in (3, 4, 5))
    print("%-4s %-22s %5.0f kB  x %7.2f..%-7.2f y %7.2f..%-7.2f z %6.2f..%-6.2f%s" %
          ("ok" if ok else "FAIL", name, size / 1000, box[0], box[3], box[1], box[4],
           box[2], box[5], note))
    return ok


def models():
    ok = True
    built = {}
    for mod in d.MODULES:
        mesh = build_module(mod)
        built[mod["ref"]] = mesh
        w, h = mod["size"][0] / 2, mod["size"][1] / 2
        if mod["model"] == "uno_r3.wrl":
            o, u, j = d.UNO_OUTLINE, d.UNO_USB, d.UNO_JACK
            limit = (min(o[0], u[0], j[0]), min(o[1], u[1]), TABLE,
                     o[2], max(o[3], j[3]), MODULE_Z)
        else:
            limit = (-w, -h, TABLE, w, h, MODULE_Z)
        gaps = max(anchor_gap(mesh, a) for a in mod["anchors"].values())
        good = gaps <= 0.3
        ok &= write(mesh, mod["model"], limit,
                    note="  anchors %.2f" % gaps + ("" if good else "  ANCHOR MISS"))
        ok &= good
    onboard = {}
    for p in d.PARTS:
        if not p["model"]:
            continue
        mesh = Mesh()
        getattr(vrml_boards, p["model"][:-4])(mesh, d, p)
        origin = d.hole_xy(p["holes"]["1"][0])
        onboard[p["ref"]] = (mesh, origin)
        shape = (p["model"], tuple(sorted(
            (k, tuple(v)) for k, v in vrml_boards.rel_holes(d, p).items())))
        done = onboard.setdefault("_" + p["model"], shape)
        assert done == shape, "parts sharing %s have different holes" % p["model"]
    seen = set()
    for p in d.PARTS:
        if p["model"] and p["model"] not in seen:
            seen.add(p["model"])
            mesh = onboard[p["ref"]][0]
            limit = (-8, -8, -3.0, 16, 16, 16.0)
            ok &= write(mesh, p["model"], limit)
    return ok, built, onboard


# ---------------------------------------------------------------- wiring data
def short_name(mod):
    words = mod["label"].replace("(", " ").split()
    if mod["model"] == "push_button.wrl":
        return "BTN" + words[-1]
    if mod["model"].startswith("strip_"):
        return words[0]
    plain = [w for w in words if not any(c.isdigit() for c in w)]
    return (plain or words)[-1]


def pin_text(ref, pin):
    name = d.pin_name(ref, pin)
    if name.isdigit():
        net = parts[ref]["pins"][pin]
        name = "IN" if net.endswith("_IN") else "OUT"
    return name.replace("_OUT_", " ")


def far_text(ref, pin):
    """Tag at a landing hole: what is on the other end of the wire."""
    mod = modules[ref]
    name = pin_text(ref, pin)
    if mod["model"] == "uno_r3.wrl":
        return name
    who = short_name(mod)
    return name if name.startswith(who[:3]) and who[:3] == "SPE" or \
        name.startswith("SPK") else "%s %s" % (who, name)


def collect():
    """Every overlay wire with its two ends."""
    out = []
    for mref, mpin, jref, jpin, colour, sec in d.WIRES:
        out.append(dict(a=(mref, mpin), hole=d.hole_xy(parts[jref]["holes"][jpin][0]),
                        hole_name=d.hole_name(parts[jref]["holes"][jpin][0]),
                        b=None, colour=colour, section=sec))
    for aref, apin, bref, bpin, colour, sec in d.DIRECT_WIRES:
        out.append(dict(a=(aref, apin), b=(bref, bpin), hole=None, colour=colour,
                        section=sec))
    return out


def outward(mod_rect, xy, e):
    """Direction a wire leaves an anchor: its exit, else the nearest edge."""
    if e != (0, 0):
        return e
    x, y = xy
    x1, y1, x2, y2 = mod_rect
    return min(((x - x1, (-1, 0)), (x2 - x, (1, 0)), (y - y1, (0, -1)),
                (y2 - y, (0, 1))))[1]


def end_info(ref, pin, rects):
    (x, y, z), e, kind = d.anchor_world(ref, pin)
    e = outward(rects[ref], (x, y), e)
    return dict(ref=ref, pin=pin, xy=(x, y), z=z, e=e, kind=kind)


def stub(grid, end, rect):
    """Straight cells from an anchor to just outside its module."""
    x, y = end["xy"]
    ex, ey = end["e"]
    if ex:
        edge = rect[2] if ex > 0 else rect[0]
        length = abs(edge - x) + EXIT_MARGIN
    else:
        edge = rect[3] if ey > 0 else rect[1]
        length = abs(edge - y) + EXIT_MARGIN
    i, j = grid.cell(x, y)
    n = max(2, int(math.ceil(length / vrml_route.STEP)))
    cells = [(i + ex * k, j + ey * k) for k in range(n + 1)]
    return cells, vrml_route.DIRS.index((ex, ey))


def edge_entry(hole, rect):
    """A hole close to a board edge, wired to a module beyond that edge, is
    entered straight from that edge, leaving the inner side free for its tag."""
    x, y = hole
    for near, beyond, heading in ((x, rect[2] <= 0, (1, 0)),
                                  (d.BOARD_W - x, rect[0] >= d.BOARD_W, (-1, 0)),
                                  (y, rect[3] <= 0, (0, 1)),
                                  (d.BOARD_H - y, rect[1] >= d.BOARD_H, (0, -1))):
        if near < 10.0 and beyond:
            return vrml_route.DIRS.index(heading)
    return None


# ---------------------------------------------------------------- tags
def pin_label(end, mod, mesh):
    """Pin name printed on the module, just inward from the anchor."""
    lab = L.Label(pin_text(end["ref"], end["pin"]), "pin")
    x, y = end["xy"]
    ex, ey = end["e"]
    key = "strip" if mod["model"].startswith("strip_") else mod["model"]
    off = vrml_modules.TAG_START[key] + lab.w / 2
    lab.place(x - ex * off, y - ey * off, 0 if ex else 90)
    lab.z = top_under(mesh, mod, lab.rect) + 0.15
    return lab


# ---------------------------------------------------------------- checks
def runs(wire):
    """Plan-view straight runs: (horizontal, fixed, lo, hi, z)."""
    out = []
    for (a, b), z in zip(zip(wire["pts"], wire["pts"][1:]), wire["zs"]):
        if abs(a[1] - b[1]) < 1e-6:
            out.append((True, a[1], min(a[0], b[0]), max(a[0], b[0]), z))
        else:
            assert abs(a[0] - b[0]) < 1e-6, "diagonal run"
            out.append((False, a[0], min(a[1], b[1]), max(a[1], b[1]), z))
    return out


def crosses(p, q):
    """Two perpendicular runs cross inside both of them."""
    return p[0] != q[0] and p[2] + 0.3 < q[1] < p[3] - 0.3 and \
        q[2] + 0.3 < p[1] < q[3] - 0.3


def spread(wires, wanted=2.05):
    """Snapping onto off-grid anchors can bring two runs a hair too close:
    slide an inner run (never one that ends on an anchor or hole) apart."""
    for a in wires:
        for b in wires:
            if a is b:
                continue
            for i in range(1, len(a["runs"]) - 1):
                p = a["runs"][i]
                for q in b["runs"]:
                    gap = p[1] - q[1]
                    if p[0] == q[0] and min(p[3], q[3]) - max(p[2], q[2]) > 0.6                             and abs(gap) < 2.0:
                        new = q[1] + math.copysign(wanted, gap)
                        axis = 1 if p[0] else 0
                        for k in (i, i + 1):
                            pt = list(a["pts"][k])
                            pt[axis] = new
                            a["pts"][k] = tuple(pt)
                        a["runs"] = runs(a)
                        p = a["runs"][i]


def run_rect(r, rad=W.R):
    h, f, lo, hi, _ = r
    return (lo, f - rad, hi, f + rad) if h else (f - rad, lo, f + rad, hi)


def label_of(wire):
    a = "%s.%s" % wire["a"]
    return a + (" > " + wire["hole_name"] if wire["hole"] else " > %s.%s" % wire["b"])


def check(wires, labels, rects, part_rects, holes, links):
    """Plan-view quality metrics for one view. -> (text lines, hard failures)."""
    close, low, over_body, over_hole, hidden = [], [], [], [], []
    min_sep, min_dz, crossings = 1e9, 1e9, 0
    for i, a in enumerate(wires):
        for b in wires[i + 1:]:
            for p in a["runs"]:
                for q in b["runs"]:
                    if p[0] == q[0]:
                        if min(p[3], q[3]) - max(p[2], q[2]) > 0.6:
                            sep = abs(p[1] - q[1])
                            min_sep = min(min_sep, sep)
                            if sep < 2.0 - 1e-6:
                                close.append((label_of(a), label_of(b), sep))
                    elif crosses(p, q):
                        crossings += 1
                        dz = abs(p[4] - q[4])
                        min_dz = min(min_dz, dz)
                        if dz < 2.0:
                            low.append((label_of(a), label_of(b), dz))
    for w in wires:
        own = {w["a"][0]} | ({w["b"][0]} if w["b"] else set())
        for ref, rect in list(rects.items()) + list(part_rects.items()):
            if ref not in own and any(L.overlap(run_rect(r, 0.0), rect) for r in w["runs"]):
                over_body.append((label_of(w), ref))
        for h in holes:
            if w["hole"] and math.dist(h, w["hole"]) < 0.1:
                continue
            for r in w["runs"]:
                x, y = h
                u, v = (x, y) if r[0] else (y, x)
                if math.hypot(max(r[2] - u, 0, u - r[3]), v - r[1]) < L.HOLE_R:
                    over_hole.append((label_of(w), h))
                    break
    bad = []
    for i, a in enumerate(labels):
        for b in labels[i + 1:]:
            if L.overlap(a.rect, b.rect):
                bad.append("tag %r overlaps tag %r" % (a.string, b.string))
        for h in holes:
            if L.overlap(a.rect, L.hole_rect(h)):
                bad.append("tag %r covers hole at (%.1f, %.1f)" % ((a.string,) + h))
        for ref, rect in list(rects.items()) + list(part_rects.items()):
            if ref != a.owner and L.overlap(a.rect, rect):
                bad.append("tag %r overlaps body %s" % (a.string, ref))
        for w in wires:
            if any(L.overlap(a.rect, run_rect(r)) for r in w["runs"]):
                hidden.append((a.string, label_of(w)))
    for a in labels:
        if any(L.overlap(a.rect, r) for r in links):
            hidden.append((a.string, "a board link"))
    line = ("%2d wires %2d tags | min parallel gap %4.2f mm, %d pairs < 2 | %3d crossings, "
            "min dz %s, %d low | over bodies %d, over holes %d | tag overlaps %d, "
            "tags under wires %d" % (
                len(wires), len(labels), min_sep if min_sep < 1e8 else 0, len(close),
                crossings, "%.1f" % min_dz if crossings else "-", len(low),
                len(over_body), len(over_hole), len(bad), len(hidden)))
    detail = ["close %s | %s %.2f" % c for c in close] + \
             ["low crossing %s | %s dz %.1f" % c for c in low] + \
             ["wire %s over body %s" % c for c in over_body] + \
             ["wire %s over hole (%.1f, %.1f)" % ((c[0],) + c[1]) for c in over_hole] + \
             ["tag %r under wire %s" % c for c in hidden] + bad
    return line, detail, bad + hidden


# ---------------------------------------------------------------- overlay
def overlay(built, onboard):
    rects = {m["ref"]: world_rect(m, built[m["ref"]].bbox()) for m in d.MODULES}
    part_rects = {}
    for ref, value in onboard.items():
        if ref.startswith("_"):
            continue
        mesh, (ox, oy) = value
        b = mesh.bbox()
        part_rects[ref] = (ox + b[0], oy + b[1], ox + b[3], oy + b[4])
    holes = [d.hole_xy(h) for h in sorted(d.used_holes())]
    board = (0.0, 0.0, d.BOARD_W, d.BOARD_H)
    wires = collect()
    for w in wires:
        w["end_a"] = end_info(*w["a"], rects)
        w["end_b"] = end_info(*w["b"], rects) if w["b"] else None

    links = []
    for _, a, b, _, _, _ in d.LINKS:
        (ax, ay), (bx, by) = d.hole_xy(d.hole(a)), d.hole_xy(d.hole(b))
        links.append((min(ax, bx) - W.R, min(ay, by) - W.R,
                      max(ax, bx) + W.R, max(ay, by) + W.R))
    placer = L.Placer(board, holes, list(rects.values()) + list(part_rects.values())
                      + links)
    labels = []
    # 1. pin names on the modules (fixed positions)
    for w in wires:
        for end in (w["end_a"], w["end_b"]):
            if end:
                lab = pin_label(end, modules[end["ref"]], built[end["ref"]])
                lab.owner, lab.wire = end["ref"], w
                placer.rects.append(lab.rect)
                labels.append(lab)
    # 2. tags beside the landing holes, most crowded holes first
    landing = [w for w in wires if w["hole"]]

    def crowd(w):
        return -sum(math.dist(w["hole"], h) < 9.0 for h in holes)

    # keep tags out of the straight path of every wire that has one
    corridors = []
    for w in landing:
        (ax, ay), (bx, by) = w["end_a"]["xy"], w["hole"]
        if min(abs(ax - bx), abs(ay - by)) < 0.7:
            corridors.append((min(ax, bx) - W.R, min(ay, by) - W.R,
                              max(ax, bx) + W.R, max(ay, by) + W.R))
    placer.wires = corridors
    for w in sorted(landing, key=lambda w: (crowd(w), w["hole"])):
        lab = L.Label(far_text(*w["a"]), "hole")
        lab.owner, lab.wire = None, w
        mx = (rects[w["a"][0]][0] + rects[w["a"][0]][2]) / 2 - w["hole"][0]
        my = (rects[w["a"][0]][1] + rects[w["a"][0]][3]) / 2 - w["hole"][1]
        if abs(mx) > abs(my):
            prefer = (-1 if mx > 0 else 1, 0)
        else:
            prefer = (1 if w["hole"][0] < d.BOARD_W / 2 else -1, 0)
        assert placer.beside_hole(lab, w["hole"], prefer), "no room for " + lab.string
        labels.append(lab)

    # 3. routes
    everything = list(rects.values()) + [board]
    bounds = (min(r[0] for r in everything) - 14, min(r[1] for r in everything) - 14,
              max(r[2] for r in everything) + 14, max(r[3] for r in everything) + 14)
    hx, hy = d.hole_xy((1, 0))

    def make_grid():
        grid = vrml_route.Grid(hx, hy, bounds)
        for r in rects.values():
            grid.add_rect(r, 400.0, 0.7)
        for r in part_rects.values():
            grid.add_rect(r, 90.0, 0.7)
        for r in links:          # crossing is fine, running along a link hides it
            grid.add_rect(r, 12.0, 0.7)
        for h in holes:
            grid.add_rect((h[0], h[1], h[0], h[1]), 90.0, 0.2)
        for lab in labels:
            if lab.kind == "hole":
                grid.add_rect(lab.rect, 150.0, 0.55)
        return grid

    grid = make_grid()
    jobs = []
    for w in wires:
        s0, dir0 = stub(grid, w["end_a"], rects[w["a"][0]])
        job = dict(wire=w, stub0=s0, dir0=dir0, own={})
        if w["hole"]:
            g = grid.cell(*w["hole"])
            job.update(goal=g, goal_dir=edge_entry(w["hole"], rects[w["a"][0]]),
                       stub1=[g])
            job["own"] = {g[1] * grid.nx + g[0]: 90.0}
        else:
            s1, dir1 = stub(grid, w["end_b"], rects[w["b"][0]])
            job.update(goal=s1[-1], goal_dir=dir1 ^ 1, stub1=s1)
        jobs.append(job)
    for job in vrml_route.best_route(make_grid, jobs):
        w = job["wire"]
        pts = vrml_route.corners(grid, job["cells"])
        pts = vrml_route.snap_end(pts, w["end_a"]["xy"])
        if w["end_b"]:
            pts = vrml_route.snap_end(pts[::-1], w["end_b"]["xy"])[::-1]
        else:
            pts[-1] = w["hole"]
        w["pts"], w["zs"] = pts, W.run_heights(pts)
        w["runs"] = runs(w)
    spread(wires)
    for w in wires:
        crossed = {i for i, p in enumerate(w["runs"]) for o in wires if o is not w
                   for q in o["runs"] if crosses(p, q)}
        w["zs"] = W.run_heights(w["pts"], crossed)
        w["runs"] = runs(w)

    # 4. move any landing tag a wire could not avoid, then add the module name
    #    plates, all clear of wires and tags
    placer.wires = [run_rect(r) for w in wires for r in w["runs"]]
    for lab in labels:
        if lab.kind == "hole" and any(L.overlap(lab.rect, r) for r in placer.wires):
            placer.rects.remove(lab.rect)
            lab.leader = None
            assert placer.beside_hole(lab, lab.wire["hole"], (0, 0)),                 "no room for " + lab.string
            print("  moved tag %r clear of the wires" % lab.string)
    names = {}
    for mod in sorted(d.MODULES, key=lambda m: -len(m["label"])):
        lab = L.Label(mod["label"], "name")
        lab.owner, lab.wire = None, None
        assert placer.around(lab, rects[mod["ref"]]), "no room for " + lab.string
        names[mod["ref"]] = lab

    # 5. views
    print("\nwiring checks (plan view; gap = centre-to-centre of parallel runs)")
    failures, details = [], []
    results = []
    for key in [s[0] for s in d.SECTIONS] + ["all"]:
        pick = [w for w in wires if key in ("all", w["section"])]
        mine = [x for x in labels if any(x.wire is w for w in pick)]
        involved = {w["a"][0] for w in pick} | {w["b"][0] for w in pick if w["b"]}
        mine += [names[r] for r in sorted(involved)]
        mesh = Mesh()
        for w in pick:
            a, b = w["end_a"], w["end_b"]
            start = (a["z"], a["kind"])
            end = (b["z"], b["kind"]) if b else (0.0, "hole")
            W.draw_wire(mesh, W.path3d(w["pts"], w["zs"], start, end), w["colour"])
            for e in (a, b):
                if e and e["kind"] == "header":
                    W.dupont(mesh, e["xy"][0], e["xy"][1], e["z"])
            if w["hole"]:
                W.dot(mesh, w["hole"][0], w["hole"][1], w["colour"])
        for _, a, b, _, colour, sec in d.LINKS:
            if key in ("all", sec):
                W.link(mesh, d.hole_xy(d.hole(a)), d.hole_xy(d.hole(b)), colour)
        if key in ("all", "power"):
            for a, b, _ in d.BUS_WIRES:
                W.bus(mesh, d.hole_xy(d.hole(a)), d.hole_xy(d.hole(b)))
        for lab in mine:
            lab.draw(mesh)
        line, detail, bad = check(pick, mine, rects, part_rects, holes, links)
        results.append((key, mesh, line))
        if key == "all":
            details = detail
        failures += bad
    ok = True
    for key, mesh, line in results:
        ok &= write(mesh, "wires_%s.wrl" % key, max_bytes=4000 * 1000)
    for key, mesh, line in results:
        print("%-8s %s" % (key, line))
    for line in details:
        print("   " + line)
    return ok and not failures


def main():
    os.makedirs(OUT, exist_ok=True)
    ok, built, onboard = models()
    ok &= overlay(built, onboard)
    print("RESULT:", "all checks passed" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
