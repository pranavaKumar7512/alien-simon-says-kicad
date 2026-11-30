"""Last step of gen_pcb.py: the StripForge KiCad plugin draws the full board's
copper strips, holes and cut markers (if any) from the cuts and wire links in design.py,
then the board is checked. The step boards are not touched.

Needs the StripForge plugin installed in KiCad (tested with 0.3.0):
  https://github.com/SomerledDesign/StripForge

Can also be run alone, on a board written by gen_pcb.py or already built:
  "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/gen_stripforge.py
Writes stripforge/stripboard.toml, out/drc.rpt (plain KiCad DRC) and
out/drc_stripforge.rpt. Exit code is non-zero if the build or StripForge's DRC fails,
or if plain KiCad DRC finds anything besides the library warnings StripForge's own
footprints cause.
"""

import json
import os
import re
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


def write_config():
    ox, oy = d.BOARD_ORIGIN
    x, y = d.hole_xy((1, 0))
    skip = ["MOD_" + m["ref"] for m in d.MODULES] + ["WIRES"]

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

# The cuts of this design. Wire links %s-%s are read from the board.
[manual]
cuts = [%s]
""" % (d.ROWS, d.COLS, round(ox + x, 4), round(oy + y, 4), (d.ROWS - 1) * d.PITCH,
       quoted(skip), d.LINKS[0][0], d.LINKS[-1][0], quoted(h for h, _ in d.CUTS))
    (PROJ / "stripforge").mkdir(exist_ok=True)
    (PROJ / CONFIG).write_text(text, encoding="utf-8", newline="\n")


def _run(args, **extra):
    return subprocess.run(args, cwd=PROJ, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **extra)


def _stripforge(folder, *args):
    # KiCad's sitecustomize.py empties sys.path, so PYTHONPATH has no effect:
    # the plugin folder is added from inside the new interpreter instead.
    boot = ("import runpy, sys; sys.path.insert(0, sys.argv.pop(1)); "
            "runpy.run_module('stripforge.cli', run_name='__main__', alter_sys=True)")
    return _run([sys.executable, "-X", "utf8", "-B", "-c", boot, str(folder), *args])


def build():
    folder = plugin_dir()
    write_config()
    (PROJ / NETLIST).parent.mkdir(parents=True, exist_ok=True)
    r = _run([str(KICLI), "sch", "export", "netlist", "--format", "kicadsexpr", "-o", NETLIST,
              d.PROJECT + ".kicad_sch"])
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        return r.returncode

    r = _stripforge(folder, "build", BOARD, "--netlist", NETLIST, "--config", CONFIG)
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
    if not made or int(made.group(1)) != len(d.CUTS):
        print("FAIL: design.py has %d track cut(s), StripForge made %s. It must add none of "
              "its own." % (len(d.CUTS), made.group(1) if made else "an unreported number"))
        return 1

    plain = plain_drc()
    r = _stripforge(folder, "drc", BOARD, "--config", CONFIG, "--kicad-cli", str(KICLI))
    (PROJ / "out" / "drc_stripforge.rpt").write_text(r.stdout, encoding="utf-8", newline="\n")
    print(r.stdout.strip())
    if r.stderr.strip():
        print(r.stderr.strip())
    return r.returncode or plain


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
