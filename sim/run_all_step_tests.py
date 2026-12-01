"""One command for every per-step test.

    python sim/run_all_step_tests.py                 # wiring check, then Wokwi for each step
    python sim/run_all_step_tests.py --wiring-only   # offline check only (free)
    python sim/run_all_step_tests.py --step 06       # one step
    python sim/run_all_step_tests.py --skip-compile  # reuse build/ from an earlier run

1. Runs sim/check_step_wiring.py for all steps (offline, free, both diagrams).
2. Runs sim/run_step_test.py for each step (compile + Wokwi on both diagrams).

If Wokwi answers with the free-plan CI minute quota error, that step prints
"SKIPPED: Wokwi quota". A skipped step is NOT a pass: it is listed separately and its
simulation is unproven. After the first quota answer the remaining steps are skipped
without calling Wokwi again. If WOKWI_CLI_TOKEN is not set the Wokwi part of every step is
skipped the same way (never printed). The exit status is non-zero if any step FAILED
(wiring or simulation); skipped steps alone do not fail the run.

Passing is not approval to power up. See step-tests/STATUS.md.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_step_sims as gss  # noqa: E402

SIM = Path(__file__).resolve().parent
ROOT = gss.ROOT
QUOTA_TEXT = "CI minute quota"
LINE = re.compile(r"^(PASS|FAIL)\s+(\d\d-[\w-]+)\s+\[(\w+)\]", re.M)


def run(cmd):
    r = subprocess.run([sys.executable] + cmd, cwd=ROOT, env=os.environ.copy(), text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.returncode, r.stdout


def wiring(steps):
    """Return {folder: 'PASS' | 'FAIL'} from check_step_wiring.py (all diagrams must pass)."""
    code, out = run([str(SIM / "check_step_wiring.py")])
    print(out.rstrip())
    got = {}
    for verdict, folder, _mode in LINE.findall(out):
        got.setdefault(folder, []).append(verdict)
    res = {}
    for folder in steps:
        v = got.get(folder)
        res[folder] = "PASS" if v and all(x == "PASS" for x in v) and code == 0 else "FAIL"
    return res


def wokwi(folder, skip_compile, timeout):
    """Return ('PASS' | 'FAIL' | 'SKIPPED', text)."""
    cmd = [str(SIM / "run_step_test.py"), folder, "--timeout", str(timeout)]
    if skip_compile:
        cmd.append("--skip-compile")
    code, out = run(cmd)
    print(out.rstrip())
    if QUOTA_TEXT in out:
        real_fail = [l for l in out.splitlines()
                     if l.startswith("FAIL") and QUOTA_TEXT not in l]
        if not real_fail:
            return "SKIPPED", "Wokwi quota"
    if code == 0:
        return "PASS", ""
    return "FAIL", "exit %d" % code


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", help="one step, e.g. 06 or 06-strips")
    ap.add_argument("--wiring-only", action="store_true", help="skip Wokwi")
    ap.add_argument("--skip-compile", action="store_true")
    ap.add_argument("--timeout", type=int, default=30000, help="wokwi-cli timeout per run, ms")
    args = ap.parse_args()

    names = gss.step_names()
    steps = list(names.values())
    if args.step:
        steps = [f for n, f in names.items() if args.step in (f, "%02d" % n, str(n))]
        if not steps:
            sys.exit("unknown step %r" % args.step)

    print("== wiring check (offline) ==")
    wres = wiring(steps)

    sim = {}
    if args.wiring_only:
        sim = {f: ("SKIPPED", "not requested") for f in steps}
    elif not os.environ.get("WOKWI_CLI_TOKEN"):
        print("SKIPPED: WOKWI_CLI_TOKEN is not set")
        sim = {f: ("SKIPPED", "no token") for f in steps}
    else:
        quota = False
        for f in steps:
            print("\n== Wokwi %s ==" % f)
            if quota:
                print("SKIPPED: Wokwi quota")
                sim[f] = ("SKIPPED", "Wokwi quota")
                continue
            sim[f] = wokwi(f, args.skip_compile, args.timeout)
            if sim[f][0] == "SKIPPED":
                print("SKIPPED: Wokwi quota")
                quota = True

    print("\n== summary ==")
    print("%-12s %-8s %-8s" % ("step", "wiring", "wokwi"))
    for f in steps:
        s, why = sim[f]
        print("%-12s %-8s %-8s %s" % (f, wres[f], s, ("(" + why + ")") if why else ""))
    failed = [f for f in steps if wres[f] == "FAIL" or sim[f][0] == "FAIL"]
    skipped = [f for f in steps if sim[f][0] == "SKIPPED"]
    if skipped:
        print("SKIPPED (simulation not run, NOT a pass): " + ", ".join(skipped))
    if failed:
        print("FAILED: " + ", ".join(failed))
    else:
        print("no step failed" + (" (but see SKIPPED above)" if skipped else ""))
    print("A pass here is not approval to power up.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
