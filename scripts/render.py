"""3D renders of the full board and every step board into out/renders/.

  python scripts/render.py                    all renders, final quality
  python scripts/render.py --draft [name...]  small and fast, into out/work-layout/draft
Run gen_pcb.py (and the 3D model generator) first.
"""

import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
KICLI = os.environ.get("KICAD_CLI", "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe")

# Camera framing. KiCad fits the board outline (160 x 100); the whole project
# (modules reach x -80..235, y -118..152) needs a smaller zoom and a small pan.
TOP = ["--zoom", "0.56", "--pan", "0.8,-2.7,0"]
ISO = ["--perspective", "--rotate", "-45,0,0", "--zoom", "0.58", "--pan", "0.5,-1.9,0"]
BOTTOM = ["--side", "bottom", "--zoom", "1.38"]
CLOSE = ["--zoom", "1.4"]


def render(pcb, out, args, size, quality):
    cmd = [KICLI, "pcb", "render", "--quality", quality, "--width", str(size[0]),
           "--height", str(size[1]), "--use-board-stackup-colors",
           "--background", "opaque", *args, "-o", out, pcb]
    r = subprocess.run(cmd, capture_output=True, text=True)
    ok = r.returncode == 0 and os.path.exists(out)
    print(("ok   " if ok else "FAIL ") + os.path.relpath(out, PROJ))
    if not ok:
        print(r.stdout[-1500:], r.stderr[-1500:])
    return ok


def main(argv):
    draft = "--draft" in argv
    only = [a for a in argv if not a.startswith("--")]
    size, quality = ((1200, 800), "basic") if draft else ((2432, 1632), "high")  # writes 2408 x 1600
    folder = os.path.join(PROJ, "out", "work-layout/draft" if draft else "renders")
    os.makedirs(folder, exist_ok=True)
    full = os.path.join(PROJ, "alien-simon-says.kicad_pcb")
    jobs = [(full, "full-top", TOP), (full, "full-iso", ISO),
            (full, "full-bottom", BOTTOM), (full, "full-board-closeup", CLOSE)]
    for pcb in sorted(glob.glob(os.path.join(PROJ, "build-steps", "*", "*.kicad_pcb"))):
        name = os.path.splitext(os.path.basename(pcb))[0]
        jobs += [(pcb, name + "-top", TOP), (pcb, name + "-iso", ISO)]
    results = [render(pcb, os.path.join(folder, name + ".png"), args, size, quality)
               for pcb, name, args in jobs
               if not only or any(o in name for o in only)]
    print("%d/%d renders written" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
