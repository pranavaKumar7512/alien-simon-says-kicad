#!/usr/bin/env python3
"""Bench build files from scripts/design.py.

Run from the project root:  python scripts/gen_docs.py
Writes docs/wires.csv, docs/direct_wires.csv, docs/links.csv, docs/cuts.csv,
docs/parts.csv and docs/BUILD_GUIDE.md. Deterministic: same input, same output.
Only reads design.py; never edit the data there from here.
"""
import csv
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as d  # noqa: E402
import step_tests_text as stt  # noqa: E402

ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")

STEP = {key: i + 1 for i, (key, _, _) in enumerate(d.SECTIONS)}
TITLE = {key: title for key, title, _ in d.SECTIONS}
DESC = {key: desc for key, _, desc in d.SECTIONS}
PARTS = d.parts_by_ref()
MODULES = d.modules_by_ref()
JW_RE = re.compile(r"^[JW]\d+$")          # J = wire landing groups, W = links
RAILS = ("+5V", "GND_LOAD", "GND_LOGIC")
UNO = "A1"

WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)


def hn(h):
    return d.hole_name(h)


def colour_text(hexcode):
    return "%s (%s)" % (d.COLOUR_NAMES[hexcode], hexcode)


def write_csv(name, header, rows):
    path = os.path.join(DOCS, name)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    return path


# --------------------------------------------------------------------------
# CSV files
# --------------------------------------------------------------------------

def csv_files():
    wires = d.wire_list()
    write_csv("wires.csv",
              ["step", "section", "from_ref", "from_name", "from_pin", "to_hole", "net", "colour"],
              [[STEP[w["section"]], w["section"], w["module"], MODULES[w["module"]]["label"],
                w["pin"], w["hole_name"], w["net"], w["colour"]] for w in wires])

    write_csv("direct_wires.csv",
              ["section", "from_ref", "from_pin", "to_ref", "to_pin", "net", "colour"],
              [[sec, a, pa, b, pb, PARTS[a]["pins"][pa], colr]
               for a, pa, b, pb, colr, sec in d.DIRECT_WIRES])

    write_csv("links.csv",
              ["step", "section", "ref", "hole_a", "hole_b", "net", "colour"],
              [[STEP[sec], sec, ref, a, b, net, colr]
               for ref, a, b, net, colr, sec in d.LINKS])

    write_csv("cuts.csv",
              ["step", "section", "hole"],
              [[STEP[sec], sec, h] for h, sec in d.CUTS])

    rows = []
    for p in d.PARTS:
        if not p["on_board"] or JW_RE.match(p["ref"]):
            continue
        for pin in sorted(p["holes"], key=int):
            for h in p["holes"][pin]:
                rows.append([STEP[p["section"]], p["section"], p["ref"], p["value"], pin,
                             hn(h), p["pins"][pin] or ""])
    write_csv("parts.csv",
              ["step", "section", "ref", "value", "pin", "hole", "net"], rows)


# --------------------------------------------------------------------------
# Copper state, step by step (what the multimeter should see)
# --------------------------------------------------------------------------

def hole_steps():
    """hole -> set of steps (1-based) in which it is used."""
    st = {}

    def put(h, s):
        st.setdefault(h, set()).add(s)

    for _, _, jref, jpin, _, sec in d.WIRES:
        put(PARTS[jref]["holes"][jpin][0], STEP[sec])
    for p in d.PARTS:
        if p["on_board"] and not JW_RE.match(p["ref"]):
            for hs in p["holes"].values():
                for h in hs:
                    put(h, STEP[p["section"]])
    for _, a, b, _, _, sec in d.LINKS:
        put(d.hole(a), STEP[sec])
        put(d.hole(b), STEP[sec])
    for a, b, _ in d.BUS_WIRES:
        put(d.hole(a), STEP["power"])
        put(d.hole(b), STEP["power"])
    return st


def net_map():
    m = {}
    for h, (_, _, net) in d.used_holes().items():
        if net:
            m[h] = net
    for a, b, net in d.BUS_WIRES:
        m[d.hole(a)] = net
        m[d.hole(b)] = net
    return m


def standalone(s):
    """Steps on the board when a step's meter check runs: power step 1 plus step s.
    Each check must work on a board where only these steps are built."""
    return {1, s}


def copper(steps):
    """Copper state with only the given steps built. Returns (group(hole) -> id or None)."""
    cuts = {d.hole(h) for h, sec in d.CUTS if STEP[sec] in steps}
    seg_of, segs = {}, []
    for r in range(d.ROWS):
        start = None
        for c in range(1, d.COLS + 2):
            blocked = c > d.COLS or (c, r) in cuts
            if not blocked and start is None:
                start = c
            elif blocked and start is not None:
                idx = len(segs)
                segs.append((r, start, c - 1))
                for cc in range(start, c):
                    seg_of[(cc, r)] = idx
                start = None
    parent = list(range(len(segs)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for _, a, b, _, _, sec in d.LINKS:
        if STEP[sec] in steps:
            parent[find(seg_of[d.hole(a)])] = find(seg_of[d.hole(b)])

    def group(h):
        return find(seg_of[h]) if h in seg_of else None

    return group, cuts


def check_no_shorts(hnet, st):
    """No short in the full build order (steps 1..s) nor in any standalone build."""
    n = len(d.SECTIONS)
    builds = [set(range(1, s + 1)) for s in range(1, n + 1)]
    cumulative = len(builds)
    builds += [standalone(s) for s in range(1, n + 1)]
    for i, steps in enumerate(builds):
        group, _ = copper(steps)
        seen, pieces = {}, {}
        for h, net in hnet.items():
            if st.get(h, set()) & steps and group(h) is not None:
                seen.setdefault(group(h), set()).add(net)
                pieces.setdefault(net, set()).add(group(h))
        for g, nets in seen.items():
            assert len(nets) == 1, "steps %s: short between %s" % (sorted(steps), sorted(nets))
        if i < cumulative:
            # Cumulative build: every net built so far must be one piece of copper.
            for net, gs in pieces.items():
                assert len(gs) == 1, "steps %s: net %s is not one piece" % (sorted(steps), net)


def step_checks(key, s, st, hnet):
    """Multimeter lines for the end of step s. Returns (together, not_beep, cuts).
    Every hole named here is used by step 1 or step s and is joined only by copper,
    links and cuts of step 1 and step s, so each check works on a board where only
    power step 1 plus this step is built."""
    steps = standalone(s)
    group, _ = copper(steps)
    built = {}
    for h, net in hnet.items():
        if st.get(h, set()) & steps:
            built.setdefault(net, []).append(h)
    touched = sorted({hnet[h] for h, v in st.items() if s in v and h in hnet})

    together, not_beep = [], []
    for n in touched:
        hs = sorted(built[n], key=lambda h: (h[1], h[0]))
        if len({group(h) for h in hs}) != 1:
            raise SystemExit("step %d: net %s is not one piece with only steps %s built"
                             % (s, n, sorted(steps)))
        together.append("**%s**: %s" % (n, ", ".join(hn(h) for h in hs)))

        others = [m for m in RAILS if m in built and m != n]
        others += [m for m in touched if m != n and m not in RAILS and m > n]
        parts = []
        for m in others:
            if {n, m} == {"GND_LOAD", "GND_LOGIC"}:
                continue  # joined inside the Uno once its wires are on; see Power
            mh = [h for h in sorted(built[m], key=lambda h: (h[1], h[0]))
                  if group(h) != group(hs[0])]
            if not mh:
                warn("step %d: %s and %s share copper" % (s, n, m))
                continue
            parts.append("%s at %s" % (m, hn(mh[0])))
        if parts:
            not_beep.append("**%s** at %s must NOT beep with %s" % (
                n, hn(hs[0]), "; ".join(parts)))

    cut_lines = []
    for h, sec in d.CUTS:
        if sec != key:
            continue
        c, r = d.hole(h)
        left, right = hn((c - 1, r)), hn((c + 1, r))
        if group((c - 1, r)) == group((c + 1, r)):
            warn("step %d: cut %s does not separate" % (s, h))
        cut_lines.append("%s: %s and %s must NOT beep" % (h, left, right))
    return together, not_beep, cut_lines


# --------------------------------------------------------------------------
# BUILD_GUIDE.md
# --------------------------------------------------------------------------

def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |",
           "|" + "|".join("---" for _ in header) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return out


def sections_of_ref():
    refs = {}
    for mref, _, _, _, _, sec in d.WIRES:
        refs.setdefault(mref, set()).add(sec)
    for a, _, b, _, _, sec in d.DIRECT_WIRES:
        refs.setdefault(a, set()).add(sec)
        refs.setdefault(b, set()).add(sec)
    return refs


def module_pin_label(mref, mpin):
    if mref == UNO:
        return "Uno pin %s" % d.pin_name(mref, mpin)
    return "%s pin %s (%s)" % (mref, mpin, d.pin_name(mref, mpin))


def soldered_parts():
    """Parts (not landing holes or links) that are soldered on the board."""
    return [p["ref"] for p in d.PARTS if p["on_board"] and not JW_RE.match(p["ref"])]


def cut_intro():
    if not d.CUTS:
        return ["## Cuts", "",
                "This build needs **no track cuts**. Do not cut any strip.", ""]
    return [
        "## Cuts (copper side, one hole each)",
        "",
        "Each cut breaks one copper strip at one hole. Cut on the **copper side**.",
        "",
        "1. Mark the hole. Push a spare wire down through it from the component (top) side.",
        "2. Turn the board **left to right**, so the copper side faces you and column 1 is on "
        "the **right**. Row A is still at the top.",
        "3. Count from the **right** edge. Hole number N from the right edge is column N. "
        "The cut tables give the same N for each cut. Do not count from the left edge "
        "when the board is flipped: the spare holes past column 60 sit there.",
        "4. Check the wire in the hole. It must be the hole you want. Then cut with the "
        "stripboard cutter: turn it in the hole until the copper strip is broken there.",
        "5. Check with the meter. The two sides of each cut must not beep. The cut checks are "
        "listed in each step.",
        "",
    ]


def guide_intro():
    n_wires = len(d.WIRES)
    lands = sorted((p["ref"] for p in d.PARTS if p["ref"].startswith("J")),
                   key=lambda r: int(r[1:]))
    return [
        "# Build guide - Alien Simon Says on the 160 x 100 mm stripboard",
        "",
        "Rev %s, %s. Generated from `scripts/design.py` by `scripts/gen_docs.py`. "
        "Do not edit by hand: change the design and regenerate." % (d.REVISION, d.DATE),
        "",
        "**Nothing is powered while you wire.** Read the Power section at the end before "
        "you connect any supply. This guide is **not** power-up approval.",
        "",
        "**Wiring only.** The board carries wires, wire links and %s. Every module and "
        "switch stays off the board and is joined to it by wires. There is no fuse and no "
        "bulk capacitor (see Power)." % ", ".join(soldered_parts()),
        "",
        "Totals: %d module wires, %d direct module-to-module wires, %d links, %d cuts, "
        "%d bus wires, %d on-board part pads." % (
            n_wires, len(d.DIRECT_WIRES), len(d.LINKS), len(d.CUTS), len(d.BUS_WIRES),
            sum(len(hs) for p in d.PARTS if p["on_board"] and not JW_RE.match(p["ref"])
                for hs in p["holes"].values())),
        "",
        "## How to read the holes",
        "",
        "- Put the board on the bench with the component side up. The 160 mm side runs "
        "left to right.",
        "- Column 1 is at the **left** edge. Row **A** is at the **top**.",
        "- A hole name is the row letters, then the column number. `AI12` is row AI, "
        "column 12. `A1` is the top-left hole.",
        "- Each row is one copper strip that runs left to right on the underside. All the "
        "holes in one row are joined%s." % (", unless a cut breaks the strip" if d.CUTS else ""),
        "- Count from the top-left hole. The grid is 60 columns and rows A to AJ.",
        "- The board may have a few spare holes past column 60 and past row AJ. Never "
        "count them. Columns are always counted from the edge that holds column 1.",
        "",
    ] + cut_intro() + [
        "## Tools and parts",
        "",
    ] + md_table(
        ["Ref", "Part", "Notes", "Where"],
        [[p["ref"], p["value"], p["desc"] or "-",
          ("on board, %d holes" % sum(len(v) for v in p["holes"].values()))
          if p["on_board"] else "off board, wire to the holes"]
         for p in d.PARTS if not JW_RE.match(p["ref"])]
    ) + [
        "",
        "Wire landing groups %s to %s and wire links %s are holes and wires, not parts." % (
            lands[0], lands[-1], ", ".join(x[0] for x in d.LINKS)),
        "",
        "Tools and extras:",
        "",
        "- Soldering iron, solder, multimeter with a continuity beep.",
    ] + (["- Stripboard cutter."] if d.CUTS else []) + [
        "- Insulated hook-up wire in the colours in the wire tables.",
        "- Bus wire, about 20 AWG tinned, for the +5V and GND_LOAD strips (fit before step 6 testing).",
        "- Prepared FAT32 microSD card with tracks 0001-0007 from the game repository `sdcard/card-mp3/`.",
        "- Regulated, current-limited 5.0 V nominal supply and a USB cable for the Uno.",
        "- Wire for heavy runs: about 20 AWG (18 AWG does not fit the 1.0 mm holes). Thinner "
        "hook-up wire is fine for signals.",
        "- 4 x 2-leg momentary push buttons (play buttons), off the board.",
        "- Wire strippers and side cutters.",
        "",
    ]


HEAVY = "about 20 AWG"


def gauge(mref, mpin):
    """Wire size for a module pin. Heavy runs: supply, driver power, motor leads."""
    if mref in ("PS1", "M2") or (mref == "U2" and mpin in ("4", "5", "6", "7")):
        return HEAVY
    return "hook-up wire"


def extra_checks(key):
    out = []
    if key == "buttons":
        out.append("Press test, one button at a time (meter on the two holes of that button):")
        for n, (sig, gnd) in enumerate(d.BUTTON_HOLES, start=1):
            out.append("- SW%d: press it. %s must beep with %s while held. Released, it must "
                       "NOT beep." % (n, sig, gnd))
        out.append("")
        gnds = [g for _, g in d.BUTTON_HOLES]
        first = d.hole(gnds[0])[0]
        out.append("- Rows AI (logic ground) and AJ (+5V once step 5 is wired) are neighbour "
                   "strips. Check the joints at %s for solder bridges: AI%d must NOT beep with "
                   "AJ%d. Meter again after the LCD step." % (", ".join(gnds), first, first))
        out.append("")
    if key == "lcd":
        out.append("- AJ8 (+5V) must NOT beep with AI9 (logic ground). AI and AJ are "
                   "neighbour strips. One solder bridge would short the supply.")
        out.append("")
    return out


def guide_tests():
    return [
        "## Testing each step",
        "",
        "Every step has a test sketch in `step-tests/` (see `step-tests/README.md`). Each step "
        "above says which sketch to upload, how to run it safely and what to expect.",
        "",
        "- One command runs everything: `%s`. It runs the offline wiring check for all 8 steps "
        "(`sim/check_step_wiring.py`), then the Wokwi simulation of each step. "
        "`--wiring-only` runs just the free offline check." % stt.SINGLE_COMMAND,
        "- " + stt.QUOTA_NOTE,
        "- Current results, per step and with what is unproven: `step-tests/STATUS.md`.",
        "- Nothing has been tested on hardware. A passing test, simulated or on the bench, is "
        "**not** approval to power up: the Power section below still applies.",
        "",
    ]


def guide_last():
    return [
        "## Bus wires (fit before step 6 testing)",
        "",
        "- With all power disconnected, fit all row A and row C leads for the complete build, "
        "including the later servo and motor leads, and clip them before fitting the bus wires. "
        "Complete the independent VB- check before connecting U2 GND to AI56, as instructed below.",
        "- Lay each bus wire along its strip on the copper side, over the joints. Do not push "
        "it through the end holes.",
        "- Use tinned bus wire, %s. The 18 AWG wire does not fit the 1.0 mm holes." % HEAVY,
        "",
    ] + md_table(["From", "To", "Net"],
                 [[a, b, net] for a, b, net in d.BUS_WIRES]) + [
        "",
        "With all power off and module and Uno wire ends disconnected, check: +5V must beep across A2 to A59. GND_LOAD must beep across C2 to C58. "
        "+5V must NOT beep with GND_LOAD.",
        "",
    ]


def upload_procedure():
    return ("With the supply unplugged and USB unplugged, disconnect from the Uno header "
            "the 5V jumper (the Uno pin labelled 5V, not analog pin A2 and not hole A2, "
            "which is soldered) and every peripheral signal jumper. Connect USB and upload, "
            "then unplug USB. With everything unpowered, refit the jumpers and check labels. "
            "USB and the 5 V supply are never connected together. The uploaded sketch starts "
            "running on USB, so the peripheral signals must stay disconnected throughout.")


def guide_step(key, s, st, hnet):
    refs = sections_of_ref()
    L = ["## Step %d - %s" % (s, TITLE[key]), "", DESC[key] + ".", ""]

    on_board = [p for p in d.PARTS
                if p["on_board"] and not JW_RE.match(p["ref"]) and p["section"] == key]
    if on_board:
        L += ["### Parts to solder on the board", ""]
        rows = []
        for p in on_board:
            for pin in sorted(p["holes"], key=int):
                for h in p["holes"][pin]:
                    rows.append([p["ref"], p["value"], d.pin_name(p["ref"], pin), hn(h),
                                 p["pins"][pin] or "(not connected)"])
        L += md_table(["Ref", "Part", "Pin", "Hole", "Net"], rows) + [""]
        L.append("")

    off = sorted(r for r in refs if key in refs[r] and r != UNO)
    if key == "power":
        L += ["### Uno and bus wires", "",
              "- Stand the Arduino Uno R3 beside the board, not on it. Its USB port must face "
              "up, as in `build-steps/01-power/`. Its pins are wired in each step below.",
              "- The Uno's two GND pins are joined inside the Uno. GND_LOAD and GND_LOGIC are "
              "also joined inside the MDD3A (its signal GND is VB-). Once those wires are on, "
              "they beep through the Uno and the driver. That is expected.",
              "- Before step 6 testing, fit all row A and C leads and the bus wires; see the bus-wire section."]
        L.append("")
    if key == "strips":
        L += ["**Before this test:** with everything unpowered, fit all row A and C leads "
              "for the complete build and the bus wires as described in the bus-wire section. "
              "Before connecting U2 GND to AI56, fit and tug-test the VB- wire at the screw "
              "terminal and C56. Measure from the actual VB- screw terminal to the PS1 negative terminal through C58: "
              "require low resistance close to that of the shorted probes. This isolates the check from the alternate Uno ground "
              "path. A loose VB- lead sends motor current through the thin logic ground and Uno. "
              "Open owner decision before connecting AI56: whether to retain U2 signal GND "
              "to AI56. The design includes it and the game reference also connects driver "
              "logic GND; do not change wiring without the owner's decision. Complete the other "
              "step 6 wiring and checks first.", ""]
    if key == "motor":
        L += ["**Prerequisite:** fit SW1 (the red play button) and its D6 and ground wiring "
              "from step 3; it provides GO when running on the supply.",
              "**Open owner decision before step 8:** whether to retain U2 signal GND to AI56. "
              "This design includes it, and the game reference also connects driver logic GND. "
              "Do not change the wiring without the owner's decision. Before connecting AI56, "
              "fit and tug-test VB- at the screw terminal and C56 with power off, then check "
              "resistance from the actual VB- screw terminal to the PS1 negative terminal through C58: "
              "require low resistance close to that of the shorted probes. "
              "The alternate Uno ground path must be disconnected for this check.",
              "Identify M1A and M1B on the MDD3A control input header, distinct from the "
              "similarly labelled motor output screw terminals. The 5V0 control-header pin is "
              "an output; do not feed it. Insulate each of the motor's four encoder leads.", ""]
    if off:
        L += ["### Off-board parts (wire them, do not solder them to the board)", ""]
        for r in off:
            L.append("- %s: %s" % (r, PARTS[r]["value"]))
        L.append("")
    if key == "buttons":
        L += ["- Each button has two legs: one wire to its signal hole, one to its ground hole. "
              "The legs are interchangeable. No resistor: the firmware uses `INPUT_PULLUP`.",
              "- Left to right: Button 1 to Button 4.", ""]
    if key == "sound":
        L += ["- The DFPlayer lies beside the board. First solder only the **board end** of its "
              "four wires and leave the DFPlayer ends free. The DFPlayer ends and the speaker "
              "come after the meter checks below.", ""]

    cuts = [(h, sec) for h, sec in d.CUTS if sec == key]
    if cuts:
        L += ["### Cuts (copper side)", ""]
        L += md_table(["Cut hole", "Column N (top view: count N from left)",
                       "Flipped: count N from the right edge"],
                      [[h, d.hole(h)[0], d.hole(h)[0]] for h, _ in cuts]) + [""]

    links = [x for x in d.LINKS if x[5] == key]
    if links:
        L += ["### Links (insulated wire on the component side, soldered at both ends)", ""]
        L += md_table(["Link", "From", "To", "Net", "Colour"],
                      [[ref, a, b, net, colour_text(colr)]
                       for ref, a, b, net, colr, _ in links]) + [""]

    wires = [w for w in d.wire_list() if w["section"] == key]
    direct = [x for x in d.DIRECT_WIRES if x[5] == key]
    # The speaker is wired to the DFPlayer only after the step 2 checks.
    late = direct if key == "sound" else []
    direct = [x for x in direct if x not in late]
    if wires or direct:
        L += ["### Wires", ""]
        L += md_table(["From", "To hole", "Net", "Colour", "Wire"],
                      [[module_pin_label(w["module"], w["pin"]), w["hole_name"], w["net"],
                        colour_text(w["colour"]), gauge(w["module"], w["pin"])]
                       for w in wires]) + [""]
        if direct:
            L += md_table(["From", "To", "Net", "Colour", "Wire"],
                          [["%s pin %s" % (a, pa), "%s pin %s" % (b, pb),
                            PARTS[a]["pins"][pa], colour_text(colr),
                            gauge(a, pa)]
                           for a, pa, b, pb, colr, _ in direct]) + [""]

    together, not_beep, cut_lines = step_checks(key, s, st, hnet)
    nxt = "step %d" % (s + 1) if s < len(d.SECTIONS) else "the Power section"
    L += ["### Check with the multimeter before %s" % nxt, ""]
    if key == "sound":
        L += ["Do these checks with the DFPlayer ends of its wires still **free** and the "
              "speaker not connected. A connected module can make a good board beep.", ""]
    if key == "power":
        L += ["With all power off and modules and Uno disconnected, +5V and GND_LOAD must NOT beep. There is no fuse, "
              "so a short here puts the supply's full current into the wiring.", ""]
    L += ["With all power off, disconnect module and Uno ends of wires for the isolated "
          "board continuity checks below. After restoring connections with power off, use "
          "resistance mode for +5V against both grounds; account for module paths and "
          "investigate persistent shorts or unexplained low resistance before applying power.", ""]
    L.append("Must beep together (same net, one piece of copper):")
    L += ["- " + t for t in together] + [""]
    if not_beep:
        L.append("Must NOT beep with modules and Uno disconnected; investigate any beep:")
        L += ["- " + t for t in not_beep] + [""]
    if cut_lines:
        L.append("Cut checks:")
        L += ["- " + t for t in cut_lines] + [""]
    L += extra_checks(key)
    if late:
        pins = [w["pin"] for w in d.wire_list() if w["module"] == "U1"]
        L += ["### After the checks: DFPlayer and speaker", "",
              "- Solder the free wire ends to the DFPlayer: %s. Its other pins stay "
              "unconnected, apart from the speaker below." % ", ".join(
                  "%s (pin %s)" % (d.pin_name("U1", p), p) for p in sorted(pins, key=int)),
              "- Solder the speaker wires straight to the DFPlayer's speaker pins. They never "
              "touch the board.", ""]
        L += md_table(["From", "To", "Net", "Colour", "Wire"],
                      [["%s pin %s (%s)" % (a, pa, d.pin_name(a, pa)),
                        "%s pin %s (%s)" % (b, pb, d.pin_name(b, pb)),
                        PARTS[a]["pins"][pa], colour_text(colr), gauge(a, pa)]
                       for a, pa, b, pb, colr, _ in late]) + [""]
    block = stt.step_block(s, key)
    block[2] = "- How to run it safely: " + upload_procedure() + (
        " Strips, servo and motor never run from USB. The Serial Monitor cannot be used "
        "while the supply is connected." if s >= 6 else " For a bench populated with loads, "
        "refit only with power off, then use the verified supply for the test. On an isolated "
        "steps 1-5 bench with no high-load peripherals fitted, USB may be used alone for the "
        "test after checking the test README and applicable ratings.")
    if key == "motor":
        block[3] = ("- What to expect: follow the disconnected-output and connected-motor "
                    "modes in `step-tests/08-motor/README.md`; observe the output and motor "
                    "yourself, because a completion indication cannot sense motion.")
    L += ["### Test sketch for this step", ""] + block + [""]
    L += ["### Look at", "",
          "- KiCad step files: `build-steps/%02d-%s/`" % (s, key),
          "- Picture: `out/renders/%02d-%s-top.png`" % (s, key), ""]
    return L


def guide_full_board(st, hnet):
    """Whole-board meter list: every step and the bus wires are on."""
    steps = set(range(1, len(d.SECTIONS) + 1))
    group, _ = copper(steps)
    built = {}
    for h, net in hnet.items():
        if st.get(h, set()) & steps:
            built.setdefault(net, []).append(h)
    order = sorted(built, key=lambda n: (n not in RAILS, RAILS.index(n) if n in RAILS else 0, n))
    first = {n: sorted(built[n], key=lambda h: (h[1], h[0]))[0] for n in order}
    rows = {n: {h[1] for h in built[n]} for n in order}
    L = ["## Whole board check (before the Power section)", "",
         "Do this with every step and the bus wires on, all power disconnected, and the module and Uno ends of wires disconnected. It covers "
         "the whole board at once, as the step checks each cover only step 1 plus that step.",
         "", "Must beep together (same net, one piece of copper):"]
    for n in order:
        hs = sorted(built[n], key=lambda h: (h[1], h[0]))
        assert len({group(h) for h in hs}) == 1, "full board: net %s not one piece" % n
        L.append("- **%s**: %s" % (n, ", ".join(hn(h) for h in hs)))
    L += ["", "Must NOT beep (each net against the three rails, and against every net on a "
          "neighbour strip, where a solder bridge would land), with modules and Uno disconnected. Investigate any beep:"]
    for n in order:
        others = [m for m in RAILS if m in built and m != n]
        others += [m for m in order if m not in RAILS and m != n and m not in others
                   and any(abs(r - q) == 1 for r in rows[n] for q in rows[m])]
        parts = []
        for m in others:
            if {n, m} == {"GND_LOAD", "GND_LOGIC"}:
                continue  # joined inside the Uno and the MDD3A once wired; see Power
            if n in RAILS and m in RAILS and RAILS.index(m) < RAILS.index(n):
                continue  # rail pair already listed
            if n not in RAILS and m not in RAILS and m < n:
                continue  # pair already listed
            assert group(first[m]) != group(first[n]), "full board: %s and %s share copper" % (n, m)
            parts.append("%s at %s" % (m, hn(first[m])))
        if parts:
            L.append("- **%s** at %s must NOT beep with %s" % (n, hn(first[n]), "; ".join(parts)))
    L += ["", "GND_LOAD and GND_LOGIC beep through the Uno and the MDD3A once those are "
          "wired. That is expected (see Power). After reconnecting with power off, check resistance "
          "from +5V to both grounds; investigate persistent shorts or unexplained low resistance "
          "while accounting for module paths before applying power.", ""]
    return L


def guide_power():
    unused_pins = sorted([pin for pin, net in PARTS["U1"]["pins"].items() if net is None],
                         key=int)
    return [
        "## Power (read before any supply is connected)",
        "",
        "- Everything stays unpowered while you wire. Keep Uno USB unplugged.",
        "- Never connect USB, the Uno barrel jack or the Uno Vin at the same time as the 5 V "
        "supply. The supply feeds the Uno 5V pin in this design, so that is a back-feed path.",
        "- The motor driver's VB+ (A56) shares the +5V supply rail with the Uno 5V wire "
        "(A2). This matches the game README's single-supply note, which feeds both from the "
        "same breakout and supersedes its older wording, and matches the breadboard build. "
        "VB+ must never come from Uno USB or Vin.",
        "- Never use a 9 V battery for the motor (FIT0458 is rated 3 to 7.5 V, 2.8 A stall).",
        "- Confirm the supply is regulated 5.0 V nominal, current-limited, and rated for the "
        "Uno, LCD, DFPlayer, servo, motor and all four strips. Record its tolerance and "
        "verify polarity and unloaded voltage before connecting it; measure under load before "
        "you trust it. Confirm protection and ratings for the weakest conductor and connector.",
        "- **No fuse and no bulk capacitor.** Both were removed from this build at the "
        "owner's decision. The owner reports that their physical build ran well; that was "
        "not verified here. Without a fuse, a short circuit lets the supply push its full "
        "current through the wiring: check resistance from +5V to both grounds with power off before every first "
        "connection and keep the supply where you can unplug it at once.",
        "- WARNING: GND_LOAD and GND_LOGIC also join inside the MDD3A, where signal GND is "
        "VB-. If the VB- wire (C56) comes loose, motor current returns through the thin logic "
        "ground and the Uno. Check the VB- screw terminal to the PS1 negative terminal through C58 before connecting AI56, as described "
        "in step 8, before any motor test.",
        "- Wire gauge: about 20 AWG for PS1-A58, PS1-C58, A56 and C56 to the MDD3A, the "
        "motor leads and the bus wires. Thinner hook-up wire is fine for signals.",
        "- Strips and motor together: do not run full-white strips with the motor until the "
        "current is measured.",
        "- Speaker: %s. The firmware default volume is 30 (`alien-simon-says/game_settings.h`, "
        "`SETTING_AUDIO_VOLUME`). Check it against the speaker rating. Lower it before the "
        "first sound test, using the commissioning value 3." % PARTS["LS1"]["value"],
        "- Motor inputs: the design has no pull-downs. With the driver unpowered, measure "
        "M1A and M1B to GND resistance at the control header; readings alone cannot prove "
        "bias because semiconductor paths may affect them. With the motor disconnected, "
        "observe the differential motor output through power-up, Uno reset, boot and shutdown "
        "using suitable differential measurement. Stop if a defined safe output cannot be "
        "demonstrated; pull-downs are an owner decision. Follow the step 08 README.",
        "- Fit the bus wires (A2 to A59, C2 to C58) before step 6 testing. Do not rely on "
        "the strip copper alone for motor or LED current.",
        "- `GND_LOAD` and `GND_LOGIC` join off the board inside the Uno and inside the MDD3A. "
        "Before the Uno and driver are wired they must not beep. Once wired, they beep "
        "through them, which is expected.",
        "- The DFPlayer pins with no net (%s) stay unconnected." % ", ".join(unused_pins),
        "- Follow every gate in `../alien-simon-says/README.md` (Power and physical limits). "
        "Verify the actual strips, servo, motor, speaker and supply ratings first.",
        "- This guide is NOT power-up approval.",
        "",
    ]


def build_guide():
    st = hole_steps()
    hnet = net_map()
    check_no_shorts(hnet, st)
    lines = guide_intro()
    for i, (key, _, _) in enumerate(d.SECTIONS, start=1):
        lines += guide_step(key, i, st, hnet)
    lines += guide_tests()
    lines += guide_last()
    lines += guide_full_board(st, hnet)
    lines += guide_power()
    lines += ["## Final: upload and try the game", "",
              "After the checks and open safety gates above are resolved, upload the physical "
              "game sketch `../alien-simon-says/alien-simon-says.ino`. " + upload_procedure(), "",
              "With the prepared FAT32 card fitted, perform a cold-start trial on the verified "
              "supply: press Start, play and check each colour and its sound, deliberately lose "
              "and observe the servo, motor and audio, then restart. Check the first sound command "
              "after cold start. Stop on unexpected motion, reset, voltage sag or heating. "
              "These observations do not replace the power and component-rating gates above.", ""]
    path = os.path.join(DOCS, "BUILD_GUIDE.md")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    return path


def main():
    os.makedirs(DOCS, exist_ok=True)
    csv_files()
    build_guide()
    for w in WARNINGS:
        print("WARNING:", w)
    print("docs written to", DOCS)


if __name__ == "__main__":
    main()
