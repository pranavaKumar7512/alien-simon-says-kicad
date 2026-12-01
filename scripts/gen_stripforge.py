"""Last step of gen_pcb.py: the StripForge KiCad plugin draws the copper strips,
holes and cut markers (if any) of the full board and of every step board, from the
cuts and wire links in design.py. Each board must come out with exactly its own
cuts and links. Each built board is copied to
<board folder>/stripforge/<name>-stripforge.kicad_pcb (not in git) for the
plugin's "Run DRC" button. The full board is then checked with both DRCs; the
step boards are only built here.

Needs the StripForge plugin installed in KiCad (tested with 0.3.0):
  https://github.com/SomerledDesign/StripForge

Can also be run alone, on boards written by gen_pcb.py or already built:
  "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/gen_stripforge.py
Writes stripforge/stripboard.toml (and one in each build-steps/<step>/stripforge/),
out/drc.rpt (plain KiCad DRC) and out/drc_stripforge.rpt. Exit code is non-zero if
a build or the full board's StripForge DRC fails, or if plain KiCad DRC finds
anything besides the library warnings StripForge's own footprints cause.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import design as d                      # noqa: E402

PROJ = HERE.parent
KICLI = Path(sys.executable).with_name("kicad-cli.exe" if os.name == "nt" else "kicad-cli")
PLUGIN = "com_github_somerleddesign_stripforge"
BOARD = d.PROJECT + ".kicad_pcb"        # relative to PROJ, so reports hold no local paths
CONFIG = "stripforge/stripboard.toml"
NETLIST = "out/work-stripforge/board.net"


def _documents():
    """The user's Documents folder (Windows lets it be moved, so ask Windows)."""
    if os.name == "nt":
        import ctypes

        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0:
            return Path(buf.value)
    return Path.home() / "Documents"


def plugin_dir():
    """Folder of the installed StripForge plugin; exits with advice if missing."""
    roots = [Path(os.environ["KICAD10_3RD_PARTY"])] if "KICAD10_3RD_PARTY" in os.environ else []
    roots += [_documents() / "KiCad" / "10.0" / "3rdparty",
              Path.home() / ".local" / "share" / "kicad" / "10.0" / "3rdparty"]
    for root in roots:
        folder = root / "plugins" / PLUGIN
        if (folder / "stripforge" / "cli.py").is_file():
            return folder
    sys.exit("StripForge plugin not found. Install it in KiCad (Plugin and Content Manager > "
             "Install from File; see README.md), then run this again.")


def step_boards():
    """[(folder name, section key)] in build order."""
    return [("%02d-%s" % (i + 1, s[0]), s[0]) for i, s in enumerate(d.SECTIONS)]


def write_config(board, config, cuts, links):
    """The stripboard.toml of one board (paths relative to PROJ)."""
    ox, oy = d.BOARD_ORIGIN
    x, y = d.hole_xy((1, 0))
    drawn = (PROJ / board).read_text(encoding="utf-8")
    # only the 3D-only footprints this board has: StripForge warns about others
    skip = [r for r in ["MOD_" + m["ref"] for m in d.MODULES] + ["WIRES"]
            if '(property "Reference" "%s"' % r in drawn]
    full = board == BOARD
    names = [link[0] for link in links]
    if full:
        read = "Wire links %s-%s are read from the board." % (names[0], names[-1])
    elif names:
        read = "Wire link(s) %s: read from the board." % ", ".join(names)
    else:
        read = "This step has no wire links."

    def quoted(items):
        return ", ".join('"%s"' % i for i in items)

    text = """# StripForge settings. Written by scripts/gen_stripforge.py: edit design.py instead.
rows = %d                    # strips A..AJ
cols = %d                    # holes along each strip
origin_mm = [%g, %g]   # centre of hole A1
strip_width_mm = 1.8         # matches StripForge's DRC rules
max_link_mm = %g           # a link may span all the strips
output = "in_place"
backup_policy = "retention"
backup_keep = 3
trim_pieces = false          # no extra cuts: only the ones listed below
# 3D pictures only (modules and hand wires); they have no pads
skip = [%s]

# The cuts of this %s. %s
[manual]
cuts = [%s]
""" % (d.ROWS, d.COLS, round(ox + x, 4), round(oy + y, 4), (d.ROWS - 1) * d.PITCH,
       quoted(skip), "design" if full else "step", read, quoted(h for h, _ in cuts))
    (PROJ / config).parent.mkdir(exist_ok=True)
    (PROJ / config).write_text(text, encoding="utf-8", newline="\n")


def _run(args, **extra):
    return subprocess.run(args, cwd=PROJ, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **extra)


def _stripforge(folder, *args):
    # KiCad's sitecustomize.py empties sys.path, so PYTHONPATH has no effect:
    # the plugin folder is added from inside the new interpreter instead.
    boot = ("import runpy, sys; sys.path.insert(0, sys.argv.pop(1)); "
            "runpy.run_module('stripforge.cli', run_name='__main__', alter_sys=True)")
    return _run([sys.executable, "-X", "utf8", "-B", "-c", boot, str(folder), *args])


def draw(folder, board, config, cuts, links):
    """StripForge builds one board in place. Non-zero if the build fails or the result
    does not have exactly `cuts` and `links`: StripForge must add none of its own."""
    write_config(board, config, cuts, links)
    r = _stripforge(folder, "build", board, "--netlist", NETLIST, "--config", config)
    summary, warnings = [], False
    for line in r.stdout.splitlines():
        warnings = line.startswith("Warnings:") or (warnings and line.startswith("  - "))
        if (warnings or line.startswith(("Parts:", "Strips:", "Cuts:", "Links:"))
                or "REJECTED" in line or "is not used" in line):
            summary.append(line)
    print("\n".join(summary))
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        return r.returncode
    made = re.search(r"(?m)^Cuts: (\d+) ", r.stdout)
    if not made or int(made.group(1)) != len(cuts):
        print("FAIL: design.py has %d track cut(s) for %s, StripForge made %s. It must add "
              "none of its own." % (len(cuts), board,
                                    made.group(1) if made else "an unreported number"))
        return 1
    path = Path(board)
    plan = json.loads((PROJ / path.parent / "stripforge" /
                       (path.stem + "-stripforge.links.json")).read_text(encoding="utf-8"))
    want = sorted((link[0], *sorted(link[1:3])) for link in links)
    got = sorted((link["ref"], *sorted((link["from"], link["to"]))) for link in plan["links"])
    if got != want or plan["unlinkable"]:
        print("FAIL: wire links of %s: design.py has %s, StripForge has %s (unlinkable: %s)"
              % (board, want, got, plan["unlinkable"]))
        return 1
    drc_copy(PROJ / path)
    return 0


def drc_copy(board):
    """The plugin's "Run DRC" takes a board without cut markers as built only if
    stripforge/<name>-stripforge.kicad_pcb exists; its rules go beside it. No
    .kicad_pro there: StripForge would take that folder for the project. copyfile
    gives a new time stamp, so the copy is never older than the board."""
    for ext in (".kicad_pcb", ".kicad_dru"):
        shutil.copyfile(board.with_suffix(ext),
                        board.parent / "stripforge" / (board.stem + "-stripforge" + ext))


def check_full(folder):
    """Both DRCs of the full board."""
    plain = plain_drc()
    r = _stripforge(folder, "drc", BOARD, "--config", CONFIG, "--kicad-cli", str(KICLI))
    (PROJ / "out" / "drc_stripforge.rpt").write_text(r.stdout, encoding="utf-8", newline="\n")
    print(r.stdout.strip())
    if r.stderr.strip():
        print(r.stderr.strip())
    return r.returncode or plain


def build():
    folder = plugin_dir()
    (PROJ / NETLIST).parent.mkdir(parents=True, exist_ok=True)
    r = _run([str(KICLI), "sch", "export", "netlist", "--format", "kicadsexpr", "-o", NETLIST,
              d.PROJECT + ".kicad_sch"])
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        return r.returncode
    rc = draw(folder, BOARD, CONFIG, d.CUTS, d.LINKS)
    if rc:
        return rc
    full = check_full(folder)

    failed = []
    for name, key in step_boards():
        base = "build-steps/" + name
        print("StripForge step", name)
        if draw(folder, "%s/%s.kicad_pcb" % (base, name), base + "/stripforge/stripboard.toml",
                [c for c in d.CUTS if c[1] == key], [w for w in d.LINKS if w[5] == key]):
            failed.append(name)
    if failed:
        print("FAIL: StripForge build of step board(s):", ", ".join(failed))
    return full or (1 if failed else 0)


def _expected(violation):
    """True for the one kind of plain DRC finding a StripForge board always has: the
    plugin's own footprints do not match an entry in a footprint library."""
    items = " ".join(i.get("description", "") for i in violation.get("items", []))
    return violation.get("type") == "lib_footprint_issues" and (
        "SF_HOLES_" in items
        or "does not include the footprint library 'StripForge'" in violation.get("description", ""))


def plain_drc():
    """KiCad's DRC without StripForge's filtering. out/drc.rpt keeps every finding (its
    date line is removed, so an unchanged board gives an unchanged file). Returns
    non-zero if there is anything besides the expected library warnings."""
    report, data = PROJ / "out" / "drc.rpt", PROJ / NETLIST.replace("board.net", "drc.json")
    for path, fmt in ((report, "report"), (data, "json")):
        path.unlink(missing_ok=True)        # never read a report left from an earlier run
        r = _run([str(KICLI), "pcb", "drc", "--severity-all", "--schematic-parity",
                  "--format", fmt, "-o", path.relative_to(PROJ).as_posix(), BOARD])
        if r.returncode != 0 or not path.is_file():
            print("kicad-cli DRC failed:", r.stdout, r.stderr)
            return 1
    text = report.read_text(encoding="utf-8")
    report.write_text(re.sub(r"(?m)^\*\* Created on .*\n", "", text), encoding="utf-8",
                      newline="\n")
    found = json.loads(data.read_text(encoding="utf-8"))
    violations = found.get("violations", [])
    unconnected = len(found.get("unconnected_items", []))
    parity = len(found.get("schematic_parity", []))
    expected = sum(map(_expected, violations))
    unexpected = len(violations) - expected
    print("plain KiCad DRC: %d violations (%d expected StripForge library warnings, %d other), "
          "%d unconnected, %d parity" % (len(violations), expected, unexpected, unconnected,
                                         parity))
    return 1 if unexpected or unconnected or parity else 0


if __name__ == "__main__":
    sys.exit(build())
