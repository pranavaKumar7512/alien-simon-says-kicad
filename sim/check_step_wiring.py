"""Free, offline wiring check for every build step (no Wokwi, no network, no minutes).

    python sim/check_step_wiring.py                      # all 8 steps, both diagrams
    python sim/check_step_wiring.py --step 06            # one step
    python sim/check_step_wiring.py --fault SW1:1        # remove one wire/link: must FAIL
    python sim/check_step_wiring.py --step 07 --fault M1:1

For each step N it checks two diagrams, exactly as gen_step_sims.py builds them:
  upto   steps 1..N
  alone  power step (1) plus step N, plus any earlier-step part the step's sketch needs
         (step 08 alone also has play button 1 on D6, wired as in step 03, for GO)
Without --fault the committed step-tests/NN-name/diagram*.json files are checked (the
files Wokwi would load). With --fault NAME (REF:PIN of a docs/wires.csv row, or a link
such as W3; same naming as run_step_test.py) the diagram is regenerated in memory with
that wire removed. A fault not present in a step's tables prints SKIP for that step.

The EXPECTED connections below are written from the game firmware (../alien-simon-says,
read only: alien-simon-says.ino, player_led_feedback.h, button_mapping order) and the part
datasheet pin names, not from docs/. When that sibling repository is present the pin
numbers used here are cross-checked against its source at start-up. For every step the
check asserts:
  1. each expected net (+5V, GND, one net per signal) is fully joined, and
  2. its connected group contains exactly the expected pins (nothing extra), so a short
     between +5V and GND, between two signals, or onto an unexpected pin fails, and
  3. any other group of 2+ pins is reported as an unexpected connection.
Exit status is non-zero if any line is FAIL.

WHAT THIS PROVES: the build tables (and the diagrams generated from them) connect the
right pins to each other in every step, with each step's power and ground pins present,
and join nothing that should stay separate.

WHAT IT DOES NOT PROVE: firmware behaviour, timing, power, current or voltage drop, rail
ratings, solder joints, cut tracks on the real board, part values (the 1 k resistor is
checked as a connection only), or that logic GND and load GND are separate (the design
joins them at the Uno GND pins, so they are one net here). It does not replace the Wokwi
simulation or the bench checks; it only catches a wrong or missing table row for free.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_step_sims as gss  # noqa: E402
import wokwi_net  # noqa: E402

ROOT = gss.ROOT
GAME = gss.GAME

# Pin numbers from the firmware (alien-simon-says.ino, player_led_feedback.h):
BUTTON_PINS = ["6", "7", "8", "A0"]          # four play buttons, left to right = red, green, blue, yellow
START_PIN, START_LED_PIN = "A1", "A3"
SERVO_PIN = "9"
MOTOR_M1A, MOTOR_M1B = "5", "A2"
MP3_RX, MP3_TX = "10", "11"                   # Uno RX <- DFPlayer TX; Uno TX -> 1k -> DFPlayer RX
STRIP_PINS = ["2", "12", "4", "3"]            # red, green, blue, yellow
LCD_SDA, LCD_SCL = "A4", "A5"


def uno(p):
    return "uno:" + p


def expected_nets():
    """{step: {net name: [pins]}}; +5V and GND entries are merged across steps."""
    cols = ["red", "green", "blue", "yellow"]
    e = {1: {"+5V": [uno("5V"), "barrel-jack-breakout:5V"],
             "GND": [uno("GND.1"), uno("GND.2"), "barrel-jack-breakout:GND"]}}
    e[2] = {"+5V": ["dfplayer-mock:VCC"], "GND": ["dfplayer-mock:GND"],
            "D10 (Uno RX <- DFPlayer TX)": [uno(MP3_RX), "dfplayer-mock:TX"],
            "D11 (Uno TX -> 1k)": [uno(MP3_TX), "mp3-tx-resistor:1"],
            "1k -> DFPlayer RX": ["mp3-tx-resistor:2", "dfplayer-mock:RX"],
            "speaker 1": ["dfplayer-mock:SPK1", "visual-speaker:SPK1"],
            "speaker 2": ["dfplayer-mock:SPK2", "visual-speaker:SPK2"]}
    e[3] = {"GND": ["button-%s:2.l" % c for c in cols]}
    for i, c in enumerate(cols):
        e[3]["button %d (%s) signal" % (i + 1, c)] = [uno(BUTTON_PINS[i]), "button-%s:1.l" % c]
    e[4] = {"GND": ["button-start:2.r", "led-start:C"],
            "Start button signal": [uno(START_PIN), "button-start:1.l"],
            "Start ring LED anode": [uno(START_LED_PIN), "led-start:A"]}
    e[5] = {"+5V": ["lcd:VCC"], "GND": ["lcd:GND"],
            "LCD SDA": [uno(LCD_SDA), "lcd:SDA"], "LCD SCL": [uno(LCD_SCL), "lcd:SCL"]}
    e[6] = {"+5V": ["neopixel-%s:VDD" % c for c in cols],
            "GND": ["neopixel-%s:VSS" % c for c in cols]}
    for i, c in enumerate(cols):
        e[6]["%s strip DIN" % c] = [uno(STRIP_PINS[i]), "neopixel-%s:DIN" % c]
    e[7] = {"+5V": ["servo-visual-only:V+"], "GND": ["servo-visual-only:GND"],
            "servo signal": [uno(SERVO_PIN), "servo-visual-only:PWM"]}
    e[8] = {"+5V": ["motor-driver-mdd3a:VB_PLUS"],
            "GND": ["motor-driver-mdd3a:GND", "motor-driver-mdd3a:VB_MINUS"],
            "driver input M1A": [uno(MOTOR_M1A), "motor-driver-mdd3a:M1A"],
            "driver input M1B": [uno(MOTOR_M1B), "motor-driver-mdd3a:M1B"],
            "motor +": ["motor-driver-mdd3a:M1_OUT_A", "motor-fit0458:MOTOR_PLUS"],
            "motor -": ["motor-driver-mdd3a:M1_OUT_B", "motor-fit0458:MOTOR_MINUS"]}
    return e


# Extra nets the "alone" diagram must have because the step's sketch needs them
# (from the sketch, not from docs/): step 08 waits for GO on play button 1 (D6).
# Net names match expected_nets() so "upto" merges them without a duplicate.
ALONE_EXTRA_NETS = {8: {"GND": ["button-red:2.l"],
                        "button 1 (red) signal": [uno(BUTTON_PINS[0]), "button-red:1.l"]}}


def expected(step, mode):
    """{net name: set of pins} for one diagram."""
    if mode == "upto":
        return merged(range(1, step + 1))
    out = merged({1, step})
    for name, pins in ALONE_EXTRA_NETS.get(step, {}).items():
        out.setdefault(name, set()).update(pins)
    return out


def merged(steps):
    out = {}
    for s in sorted(steps):
        for name, pins in expected_nets()[s].items():
            out.setdefault(name, []).extend(pins)
    return {k: set(v) for k, v in out.items()}


def firmware_crosscheck():
    """Compare this file's pin constants with the sibling firmware source, if present."""
    ino = GAME / "alien-simon-says" / "alien-simon-says.ino"
    led = GAME / "alien-simon-says" / "player_led_feedback.h"
    if not (ino.exists() and led.exists()):
        return "firmware source not found next to this repo: using built-in pin copy"
    a, b = ino.read_text(encoding="utf-8"), led.read_text(encoding="utf-8")

    def val(text, name):
        m = re.search(r"\b%s\s*=\s*([A-Za-z0-9]+)" % name, text)
        return m.group(1) if m else None

    buttons = re.search(r"BUTTON_PINS\[\d+\]\s*=\s*\{([^}]*)\}", a)
    strips = re.search(r"PLAYER_LED_DATA_PINS\[[^\]]*\]\s*=\s*\{([^}]*)\}", b)
    got = {
        "buttons+start": [x.strip() for x in buttons.group(1).split(",")] if buttons else None,
        "servo": val(a, "SERVO_PIN"), "start LED": val(a, "START_LED_PIN"),
        "M1A": val(a, "MOTOR_M1A_PIN"), "M1B": val(a, "MOTOR_M1B_PIN"),
        "mp3 RX": val(a, "MP3_RX_PIN"), "mp3 TX": val(a, "MP3_TX_PIN"),
        "strips": [x.strip().rstrip("Uu") for x in strips.group(1).split(",")] if strips else None}
    want = {"buttons+start": BUTTON_PINS + [START_PIN], "servo": SERVO_PIN, "start LED": START_LED_PIN,
            "M1A": MOTOR_M1A, "M1B": MOTOR_M1B, "mp3 RX": MP3_RX, "mp3 TX": MP3_TX, "strips": STRIP_PINS}
    bad = ["%s: firmware %s, check has %s" % (k, got[k], want[k]) for k in want if got[k] != want[k]]
    if bad:
        sys.exit("FIRMWARE PIN MISMATCH (update the constants in this file): " + "; ".join(bad))
    return "firmware pins cross-checked against the game source"


def groups(connections):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for conn in connections:
        parent[find(conn[0])] = find(conn[1])
    out = {}
    for x in list(parent):
        out.setdefault(find(x), set()).add(x)
    return list(out.values())


def check(nets, connections, part_ids):
    """Return a list of problem strings (empty = PASS). nets: expected(step, mode)."""
    problems = []
    gl = groups(connections)
    owner = {}
    for g in gl:
        for p in g:
            owner[p] = id(g)
    matched = set()
    names = {}
    for name, pins in nets.items():
        missing_parts = sorted({p.split(":")[0] for p in pins} - set(part_ids))
        if missing_parts:
            problems.append("%s: part missing from diagram: %s" % (name, ", ".join(missing_parts)))
            continue
        ids = {owner.get(p) for p in pins}
        if len(ids) > 1 or None in ids:
            # report which pins are cut off from the rest
            by = {}
            for p in sorted(pins):
                by.setdefault(owner.get(p), []).append(p)
            parts = [" + ".join(v) if k is not None else "unconnected " + " + ".join(v)
                     for k, v in sorted(by.items(), key=lambda kv: -len(kv[1]))]
            problems.append("%s: OPEN, not joined: %s" % (name, " | ".join(parts)))
            continue
        g = next(g for g in gl if next(iter(pins)) in g)
        names[id(g)] = name
        matched.add(id(g))
        extra = sorted(g - pins)
        if extra:
            problems.append("%s: SHORT/extra pins joined: %s" % (name, ", ".join(extra)))
    # distinct expected nets must not be the same group (explicit short report)
    seen = {}
    for name, pins in nets.items():
        gid = owner.get(next(iter(pins)))
        if gid is None:
            continue
        if gid in seen and all(owner.get(p) == gid for p in pins):
            problems.append("SHORT between nets '%s' and '%s'" % (seen[gid], name))
        seen.setdefault(gid, name)
    for g in gl:
        if id(g) not in matched and len(g) > 1:
            problems.append("unexpected connection: %s" % ", ".join(sorted(g)))
    return problems


def load(step, folder, mode, drop):
    """(connections, part ids) for one diagram, or None if the fault is not in this step."""
    if drop:
        try:
            conns, parts, _ = gss.net(step, mode, drop)
        except AssertionError:
            return None
        return conns, parts
    fname = "diagram.json" if mode == "upto" else "diagram-alone.json"
    d = json.loads((ROOT / "step-tests" / folder / fname).read_text(encoding="utf-8"))
    return [c[:2] for c in d["connections"]], {p["id"] for p in d["parts"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", help="step folder or number (default: all)")
    ap.add_argument("--fault", action="append", default=[], metavar="NAME",
                    help="remove a wire/link (REF:PIN or Wn) first; repeatable. The check must then FAIL")
    args = ap.parse_args()
    drop = [x for item in args.fault for x in item.split(",") if x]

    print(firmware_crosscheck())
    names = gss.step_names()
    todo = list(names.items())
    if args.step:
        todo = [(s, f) for s, f in todo if args.step in (f, "%02d" % s, str(s))]
        if not todo:
            sys.exit("unknown step %r" % args.step)
    failed = False
    for step, folder in todo:
        for mode in ("upto", "alone"):
            label = "%s [%s]%s" % (folder, mode, " fault=" + ",".join(drop) if drop else "")
            got = load(step, folder, mode, drop)
            if got is None:
                print("SKIP %s  (fault not in this step's tables)" % label)
                continue
            problems = check(expected(step, mode), *got)
            if problems:
                failed = True
                print("FAIL %s" % label)
                for p in problems:
                    print("     - " + p)
            else:
                print("PASS %s" % label)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
