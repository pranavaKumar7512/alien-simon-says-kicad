"""Compile one step's test sketch and run its scenario in Wokwi on both diagrams.

    python sim/run_step_test.py 03-buttons
    python sim/run_step_test.py 03-buttons --fault SW1:1          # remove a wire: must FAIL
    python sim/run_step_test.py 03 --only alone --skip-compile

Per step it runs the scenario on  diagram.json (upto: steps 1..N) and
diagram-alone.json (alone: power step + step N), prints PASS/FAIL for each and exits
non-zero if any fails. Needs arduino-cli, wokwi-cli and WOKWI_CLI_TOKEN (never printed).

--fault NAME removes a wire from the build tables before the diagrams are generated
(NAME is REF:PIN of a docs/wires.csv row, e.g. SW1:1 = button 1 signal wire, A1:5 =
the Uno +5V wire; or a link such as W3). Faulted diagrams go to out/work-steptests/.
The committed diagrams are otherwise checked against the tables, so a stale
diagram.json fails instead of passing silently.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_step_sims as gss  # noqa: E402

ROOT = gss.ROOT
WORK = ROOT / "out" / "work-steptests"
FQBN = "arduino:avr:uno"
DIAGRAMS = (("upto", "diagram.json"), ("alone", "diagram-alone.json"))


def find_step(arg):
    for step, folder in gss.step_names().items():
        if arg in (folder, "%02d" % step, str(step)):
            return step, folder
    sys.exit("unknown step %r; folders: %s" % (arg, ", ".join(gss.step_names().values())))


def compile_sketch(folder):
    """Same pattern as the game's build-arduino.sh: stage the sketch, compile, output to build/."""
    name = gss.sketch_name(folder)
    src = ROOT / "step-tests" / folder / name
    if not (src / (name + ".ino")).exists():
        sys.exit("no sketch %s/%s.ino" % (src, name))
    out_dir = ROOT / "step-tests" / folder / "build"
    out_dir.mkdir(exist_ok=True)
    cli = os.environ.get("ARDUINO_CLI") or shutil.which("arduino-cli") or "arduino-cli"
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / name
        shutil.copytree(src, stage)
        r = subprocess.run([cli, "compile", "--fqbn", FQBN, "--output-dir", str(out_dir), str(stage)],
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(r.stdout[-1500:], end="")
    if r.returncode != 0:
        sys.exit("FAIL compile %s" % folder)
    return out_dir / (name + ".ino.elf")


def run_wokwi(folder, elf, diagram_path, tag, timeout_ms):
    cli = os.environ.get("WOKWI_CLI") or shutil.which("wokwi-cli") or "wokwi-cli"
    d = ROOT / "step-tests" / folder
    WORK.mkdir(parents=True, exist_ok=True)
    serial = WORK / ("%s.%s.serial.log" % (folder, tag))
    if serial.exists():
        serial.unlink()
    cmd = [cli, ".", "--elf", str(elf), "--diagram-file", str(diagram_path),
           "--scenario", str(d / "scenario.yaml"), "--timeout", str(timeout_ms),
           "--serial-log-file", str(serial)]
    r = subprocess.run(cmd, cwd=d, env=os.environ.copy(), text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = serial.read_text(encoding="utf-8", errors="replace") if serial.exists() else ""
    tail = r.stdout.strip().splitlines()[-4:]
    ok = r.returncode == 0 and any(line.startswith("PASS") for line in log.splitlines())
    why = "" if ok else "wokwi-cli exit %d: %s" % (r.returncode, " | ".join(tail))
    return ok, why, log


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", help="step folder or number, e.g. 03-buttons or 3")
    ap.add_argument("--fault", action="append", default=[], metavar="NAME",
                    help="remove a wire/link (REF:PIN or Wn) before the run; repeatable")
    ap.add_argument("--only", choices=("upto", "alone"), help="run one diagram only")
    ap.add_argument("--skip-compile", action="store_true", help="reuse build/ from a previous run")
    ap.add_argument("--timeout", type=int, default=30000, help="wokwi-cli timeout per run, ms")
    args = ap.parse_args()

    if not os.environ.get("WOKWI_CLI_TOKEN"):
        sys.exit("WOKWI_CLI_TOKEN is not set")
    step, folder = find_step(args.step)
    drop = [x for item in args.fault for x in item.split(",") if x]

    name = gss.sketch_name(folder)
    elf = ROOT / "step-tests" / folder / "build" / (name + ".ino.elf")
    if not args.skip_compile or not elf.exists():
        elf = compile_sketch(folder)

    results = []
    for mode, fname in DIAGRAMS:
        if args.only and args.only != mode:
            continue
        text = gss.diagram_text(step, mode, drop)
        if drop:
            path = WORK / folder / fname
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        else:
            path = ROOT / "step-tests" / folder / fname
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                print("FAIL %s [%s]: %s is stale or missing; run python sim/gen_step_sims.py" % (folder, mode, fname))
                results.append(False)
                continue
        ok, why, _log = run_wokwi(folder, elf, path, mode + ("-fault" if drop else ""), args.timeout)
        label = "%s [%s]%s" % (folder, mode, " fault=" + ",".join(drop) if drop else "")
        print(("PASS " if ok else "FAIL ") + label + ("" if ok else "  <- " + why))
        results.append(ok)
    if not results:
        sys.exit("nothing ran")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
