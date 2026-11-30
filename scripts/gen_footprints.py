"""Footprint library lib/alien.pretty + fp-lib-table, all derived from design.py.

Used by gen_pcb.py (which also writes the Grid_* footprints); running this
file does the same full generation:
  "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/gen_footprints.py
"""

import glob
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pcbnew                           # noqa: E402
import design as d                      # noqa: E402

PROJ = os.path.dirname(HERE)
LIB = os.path.join(PROJ, "lib", "alien.pretty")
MODEL_DIR = "${KIPRJMOD}/3d/"


def mm(v):
    return pcbnew.FromMM(float(v))


def vec(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def add_pad(fp, number, x, y, kind):
    """kind: "part" = ring on both faces (marks a used hole, takes link tracks),
    "strip" = bare copper only underneath (real stripboard), "hole" = bare NPTH."""
    p = pcbnew.PAD(fp)
    p.SetNumber(number)
    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    if kind == "hole":
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        p.SetSize(vec(d.HOLE_DRILL, d.HOLE_DRILL))
        p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
    else:
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetSize(vec(d.PAD_DIA, d.PAD_DIA))
        if kind == "part":
            p.SetLayerSet(pcbnew.PAD.PTHMask())
        else:
            # KiCad always gives a plated hole F.Cu; no F.Mask, so it stays
            # covered and only the underside shows copper (as on stripboard)
            layers = pcbnew.LSET()
            layers.AddLayer(pcbnew.F_Cu)
            layers.AddLayer(pcbnew.B_Cu)
            layers.AddLayer(pcbnew.B_Mask)
            p.SetLayerSet(layers)
    p.SetDrillSize(vec(d.HOLE_DRILL, d.HOLE_DRILL))
    p.SetPosition(vec(x, y))
    fp.Add(p)


def new_footprint(board, name, descr, model=None, virtual=False):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("alien", name))
    fp.SetLibDescription(descr)
    fp.SetReference("REF**")
    fp.SetValue(name)
    for field in fp.GetFields():
        field.SetVisible(False)
    if virtual:
        fp.SetBoardOnly(True)
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
    else:
        fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    if model:
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = MODEL_DIR + model
        fp.Add3DModel(m)
    return fp


def origin_hole(part):
    """On-board footprint origin: first hole of the first pin."""
    return part["holes"][next(iter(part["holes"]))][0]


def part_pads(part):
    """[(pin, x, y)] relative to the footprint origin."""
    ox, oy = d.hole_xy(origin_hole(part))
    out = []
    for pin, holes in part["holes"].items():
        for h in holes:
            x, y = d.hole_xy(h)
            out.append((pin, round(x - ox, 3), round(y - oy, 3)))
    return out


def short_name(footprint):
    return footprint.split(":", 1)[1]


def build_library():
    """(Re)write every footprint that does not depend on a board's hole usage."""
    os.makedirs(LIB, exist_ok=True)
    for old in glob.glob(os.path.join(LIB, "*.kicad_mod")):
        os.remove(old)      # always start clean: leftovers would shift the UUIDs
    board = pcbnew.BOARD()
    done = {}
    for p in d.PARTS:
        if not p["on_board"]:
            continue
        name = short_name(p["footprint"])
        pads = part_pads(p)
        if name in done:
            assert done[name] == pads, "footprint %s used with two layouts" % name
            continue
        done[name] = pads
        fp = new_footprint(board, name, p["desc"] or p["value"], p["model"] or None)
        for pin, x, y in pads:
            add_pad(fp, pin, x, y, "part")
        save(fp)
        if p["symbol"] == "alien:Wire_Link":
            mark_jumper(name)
    for m in d.MODULES:
        save(new_footprint(board, "MOD_" + m["ref"], m["label"], m["model"], True))
    for key in ["all"] + [s[0] for s in d.SECTIONS]:
        save(new_footprint(board, "Overlay_" + key, "Wiring overlay: " + key,
                           "wires_%s.wrl" % key, True))


def save(fp):
    pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(LIB, fp)


def mark_jumper(name):
    """Tell KiCad a wire link joins its two pads (no copper track needed).
    Edited as text: the pcbnew API does not offer it."""
    path = os.path.join(LIB, name + ".kicad_mod")
    with open(path, "rb") as f:
        text = f.read().decode("utf-8")
    text, n = re.subn(
        r"(?m)^([ \t]*)\(duplicate_pad_numbers_are_jumpers no\)(\r?\n)",
        lambda m: m.group(0) + m.group(1) + '(jumper_pad_groups ("1" "2"))' + m.group(2),
        text, count=1)
    assert n == 1, "cannot mark %s as a jumper" % name
    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))


def write_fp_lib_table(folder, uri):
    with open(os.path.join(folder, "fp-lib-table"), "w", newline="\n") as f:
        f.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "alien")(type "KiCad")'
                '(uri "%s")(options "")(descr "Alien Simon Says stripboard footprints"))\n)\n'
                % uri)


def build():
    pcbnew.KIID.SeedGenerator(1000)
    build_library()
    write_fp_lib_table(PROJ, "${KIPRJMOD}/lib/alien.pretty")


if __name__ == "__main__":
    import gen_pcb
    sys.exit(gen_pcb.main())
