"""Independent electrical check of the KiCad netlist (and PCB) against the firmware.

This script deliberately does NOT import design.py. Expectations come from the
firmware sources in ../alien-simon-says, KiCad's stock Arduino symbol, the
two-ground wiring of the project's README/diagram.json and module pinouts
written below. Components are found by symbol and value text, wire landing
groups by their connectivity, never by reference designator.

Wiring-only stripboard build: the Uno, all modules and all switches are off
board; every one is wired into its own landing group, except the speaker, which
is wired straight to the DFPlayer. The supply +5 V lands directly on the +5V
net (no fuse, no bulk capacitor: owner's decision); load and logic ground are
separate nets that meet only inside modules (the Uno).

Run with KiCad's Python:
  python.exe scripts/verify_firmware.py [netlist] [--export] [--pcb board.kicad_pcb]
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent
FW = PROJ.parent / "alien-simon-says" / "alien-simon-says"
WORK = PROJ / "out" / "work-check"
KICAD = Path(os.environ.get("KICAD_DIR", "C:/Program Files/KiCad/10.0"))
SHARE = KICAD / "share" / "kicad"
CLI = KICAD / "bin" / "kicad-cli.exe"

# DFRobot DFR0299 / MP3-TF-16P module pin numbers (module pinout, not design.py).
DFPLAYER_PINOUT = {"VCC": "1", "RX": "2", "TX": "3", "SPK1": "6", "SPK2": "8"}
DFPLAYER_GND = "7"     # wired ground pin
DFPLAYER_GND2 = "10"   # second ground, common inside the module; may stay open

results = []


def check(ok, text, detail=""):
    results.append(bool(ok))
    line = "%s  %s" % ("PASS" if ok else "FAIL", text)
    if detail and not ok:
        line += "  [%s]" % detail
    print(line)
    return bool(ok)


# ---------------------------------------------------------------- s-expressions
_TOKEN = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+')


def parse_sexpr(text):
    stack = [[]]
    for tok in _TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        elif tok.startswith('"'):
            stack[-1].append(re.sub(r"\\(.)", r"\1", tok[1:-1]))
        else:
            stack[-1].append(tok)
    if len(stack) != 1 or not stack[0]:
        raise ValueError("unbalanced s-expression")
    return stack[0][0]


def kids(node, key):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == key]


def val(node, key, default=""):
    for c in kids(node, key):
        return c[1] if len(c) > 1 else default
    return default


# ---------------------------------------------------------------- firmware
def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def find(pattern, src, what):
    m = re.search(pattern, src, re.S)
    if not m:
        sys.exit("ERROR: cannot parse %s from the firmware" % what)
    return m


def pin_list(body):
    return [t.strip().rstrip("Uu") for t in body.split(",") if t.strip()]


def parse_firmware():
    ino = strip_comments((FW / "alien-simon-says.ino").read_text(encoding="utf-8"))
    led = (FW / "player_led_feedback.h").read_text(encoding="utf-8")
    led_code = strip_comments(led)
    fw = {}
    fw["buttons"] = pin_list(find(r"BUTTON_PINS\[\d*\]\s*=\s*\{([^}]*)\}", ino, "BUTTON_PINS").group(1))
    for name in ("SERVO_PIN", "START_LED_PIN", "MOTOR_M1A_PIN", "MOTOR_M1B_PIN",
                 "MP3_RX_PIN", "MP3_TX_PIN"):
        fw[name] = find(r"\b%s\s*=\s*(A?\d+)U?\s*;" % name, ino, name).group(1)
    pins = pin_list(find(r"PLAYER_LED_DATA_PINS\[[^\]]*\]\s*=\s*\{([^}]*)\}", led_code, "strip pins").group(1))
    block = find(r"PLAYER_LED_COLORS\[[^\]]*\]\s*=\s*\{(.*?)\};", led_code, "strip colours").group(1)
    colours = []
    for r, g, b in re.findall(r"\{\s*(\d+)U?\s*,\s*(\d+)U?\s*,\s*(\d+)U?\s*\}", block):
        r, g, b = int(r), int(g), int(b)
        key = (r > 0, g > 0, b > 0)
        colours.append({(True, False, False): "RED", (False, True, False): "GREEN",
                        (False, False, True): "BLUE", (True, True, False): "YELLOW"}.get(key, "?"))
    if len(pins) != 4 or len(colours) != 4 or "?" in colours or len(fw["buttons"]) != 5:
        sys.exit("ERROR: unexpected firmware table sizes: %s %s %s" % (pins, colours, fw["buttons"]))
    fw["strips"] = list(zip(colours, pins))
    fw["pixels"] = int(find(r"#define\s+PLAYER_LED_PIXELS_PER_SYMBOL\s+(\d+)", led_code, "pixel count").group(1))
    fw["orders"] = re.findall(r"NEO_([RGBW]{3,4})\s*\+\s*NEO_KHZ800", ino)
    fw["wire"] = bool(re.search(r"\bWire\.begin\(\s*\)", ino)) and "beginTransmission(0x3E)" in ino
    fw["serial"] = bool(re.search(r"\bSerial\.begin\(", ino))
    fw["softserial_order"] = bool(re.search(r"SoftwareSerial\s+\w+\(\s*MP3_RX_PIN\s*,\s*MP3_TX_PIN\s*\)", ino))
    fw["pullup"] = "INPUT_PULLUP" in ino
    fw["timer1_oc1a"] = "COM1A1" in ino
    return fw


# ---------------------------------------------------------------- Uno symbol
def uno_symbol_pins():
    """{pin number: pin name} of MCU_Module:Arduino_UNO_R3 from the stock library."""
    lib = SHARE / "symbols" / "MCU_Module.kicad_sym"
    if not lib.exists():
        lib = SHARE / "symbols" / "MCU_Module.kicad_symdir" / "Arduino_UNO_R3.kicad_sym"
    tree = parse_sexpr(lib.read_text(encoding="utf-8"))
    sym = next(s for s in kids(tree, "symbol") if s[1] == "Arduino_UNO_R3")
    pins = {}

    def walk(node):
        for c in node[1:]:
            if isinstance(c, list) and c:
                if c[0] == "pin":
                    pins[val(c, "number")] = val(c, "name")
                else:
                    walk(c)
    walk(sym)
    return pins


def arduino_numbers(uno, pin):
    """Symbol pin numbers for an Arduino pin written as in the sketch (6, A0)."""
    token = pin if pin.startswith("A") else "D" + pin
    return sorted((n for n, name in uno.items() if token in name.lstrip("~").split("/")), key=int)


# ---------------------------------------------------------------- netlist
class Netlist:
    def __init__(self, path):
        tree = parse_sexpr(Path(path).read_text(encoding="utf-8"))
        libpins = {}
        for lp in kids(kids(tree, "libparts")[0], "libpart"):
            pins = {}
            for group in kids(lp, "pins"):
                for p in kids(group, "pin"):
                    pins[val(p, "num")] = val(p, "name")
            libpins[(val(lp, "lib"), val(lp, "part"))] = pins
        self.comps = {}
        for c in kids(kids(tree, "components")[0], "comp"):
            src = kids(c, "libsource")[0]
            key = (val(src, "lib"), val(src, "part"))
            self.comps[val(c, "ref")] = dict(
                ref=val(c, "ref"), value=val(c, "value"), lib=key[0], part=key[1],
                pins=dict(libpins.get(key, {})))
        self.nets, self.pin_net = {}, {}
        for n in kids(kids(tree, "nets")[0], "net"):
            name = val(n, "name")
            nodes = [(val(x, "ref"), val(x, "pin")) for x in kids(n, "node")]
            self.nets[name] = nodes
            for node in nodes:
                self.pin_net[node] = name

    def net(self, ref, pin):
        """Net name of a pin, or None when the pin is unconnected."""
        name = self.pin_net.get((ref, pin))
        if name is None or name.startswith("unconnected-"):
            return None
        return name

    def show(self, name):
        return "%s: %s" % (name, " ".join("%s.%s" % t for t in sorted(self.nets.get(name, []))))


def kind_of(c):
    part, value = c["part"], c["value"].upper()
    if part.startswith("Arduino_UNO"):
        return "uno"
    if "DFPlayer" in part:
        return "dfplayer"
    if "NeoPixel" in part or "WS2812" in part:
        return "strip"
    if "LCD" in part:
        return "lcd"
    if part.startswith("Speaker"):
        return "speaker"
    if "Barrel" in part:
        return "barrel"
    if "Illuminated" in part:
        return "start"
    if "MDD3A" in part:
        return "driver"
    if "Servo" in part:
        return "servo"
    if part.startswith("Motor"):
        return "motor"
    if part == "Wire_Link":
        return "link"
    if part.startswith("Fuse") or part.startswith("Polyfuse"):
        return "fuse"
    if part.startswith("Conn_") or part.startswith("Screw_Terminal"):
        return "connector"
    if part.startswith("SW_") and c["lib"] != "Connector":
        return "switch"
    if c["lib"] == "Device" and (part == "R" or part.startswith("R_")):
        return "resistor"
    if c["lib"] == "Device" and part.startswith("C"):
        return "capacitor"
    if part.startswith("MountingHole") or value.startswith("MOUNT"):
        return "mechanical"
    return "unknown"


OFF_BOARD_KINDS = {"uno", "dfplayer", "switch", "strip", "lcd", "speaker", "barrel",
                   "start", "driver", "servo", "motor"}
ON_BOARD_KINDS = {"resistor", "link", "connector", "mechanical"}  # wiring only
PASS_THROUGH = {"connector", "link"}  # landing groups and wire links add no function


def ohms(text):
    m = re.match(r"\s*([\d.]+)\s*([kKmMrR]?)(\d*)", text)
    if not m:
        return None
    num, mult, frac = m.groups()
    base = float(num + ("." + frac if frac else ""))
    return base * {"": 1, "r": 1, "R": 1, "k": 1e3, "K": 1e3, "m": 1e6, "M": 1e6}[mult]


# ---------------------------------------------------------------- checks
def verify_netlist(nl, fw, uno):
    kinds = {ref: kind_of(c) for ref, c in nl.comps.items()}
    by = {}
    for ref, k in sorted(kinds.items()):
        by.setdefault(k, []).append(ref)

    print("\n== firmware ==")
    check(fw["softserial_order"], "SoftwareSerial is constructed as (MP3_RX_PIN, MP3_TX_PIN)")
    check(fw["pullup"], "buttons use INPUT_PULLUP (switch to GND, no external pull-up)")
    check(fw["wire"], "sketch drives the LCD with hardware Wire at 0x3E (Uno A4/A5)")
    check(fw["serial"], "sketch uses Serial (D0/D1 must stay free)")
    check(fw["SERVO_PIN"] == "9" and fw["timer1_oc1a"], "servo pin is D9 = Timer1 OC1A")
    check(fw["MOTOR_M1A_PIN"] in ("3", "5", "6", "11"),
          "motor M1A pin D%s is PWM capable and not on Timer1" % fw["MOTOR_M1A_PIN"])
    check(len(fw["orders"]) == 4 and set(fw["orders"]) == {"GRB"},
          "all four NeoPixel objects use WS2812B colour order GRB", str(fw["orders"]))

    print("\n== inventory ==")
    expect = {"uno": 1, "dfplayer": 1, "strip": 4, "lcd": 1, "speaker": 1, "barrel": 1,
              "start": 1, "driver": 1, "servo": 1, "motor": 1, "switch": 4, "resistor": 1,
              "fuse": 0, "capacitor": 0}
    for k, n in expect.items():
        check(len(by.get(k, [])) == n, "netlist has %d x %s" % (n, k), "found %s" % by.get(k, []))
    check(not by.get("unknown"), "no unrecognised components",
          ", ".join("%s=%s" % (r, nl.comps[r]["part"]) for r in by.get("unknown", [])))

    def one(k):
        return by[k][0] if len(by.get(k, [])) == 1 else None

    u = one("uno")
    if not u:
        check(False, "cannot continue without exactly one Arduino Uno")
        return kinds

    def pin(ref, name):
        """Pin number of a named pin on a component (None if absent)."""
        if ref is None:
            return None
        found = sorted((n for n, nm in nl.comps[ref]["pins"].items() if nm == name), key=int)
        return found[0] if found else None

    def netof(ref, name):
        p = pin(ref, name)
        return nl.net(ref, p) if p else None

    print("\n== supply rails and grounds ==")
    v5 = nl.net(u, "5")
    gnd_pins = sorted((n for n, nm in uno.items() if nm == "GND"), key=int)
    b = one("barrel")
    load = netof(b, "GND")
    uno_gnds = {nl.net(u, n) for n in gnd_pins} - {None}
    others = uno_gnds - {load}
    logic = next(iter(others)) if len(others) == 1 else None
    check(uno.get("5") == "+5V" and v5, "Uno +5V pin is connected (single external 5 V supply)")
    check(load and load in uno_gnds, "supply (load) ground reaches a Uno GND pin", str(uno_gnds))
    check(logic and len(uno_gnds) == 2,
          "logic ground is a second net on a Uno GND pin (joined to load ground inside the Uno)",
          str(uno_gnds))
    ok = check(v5 and load and logic and len({v5, load, logic}) == 3,
               "+5V, load GND and logic GND are distinct nets")
    if not ok:
        return kinds
    feed = netof(b, "5V")
    check(feed and feed == v5, "supply 5V (barrel breakout) lands directly on the +5V net",
          "barrel %s, +5V %s" % (feed, v5))
    grounds = {load, logic}

    connectors = by.get("connector", [])
    conn_nets = {c: {p: nl.net(c, p) for p in nl.comps[c]["pins"]} for c in connectors}
    claimed = {}

    def members(name, allowed, label):
        """Every node on a net must be expected: no extra devices, no shorts."""
        extra = [(r, p) for r, p in nl.nets.get(name, [])
                 if (r, p) not in allowed and kinds.get(r) not in PASS_THROUGH]
        check(not extra, "%s net carries nothing unexpected" % label,
              "extra %s on %s" % (extra, nl.show(name)))

    def via_group(want, label):
        """Exactly one wire landing group carries exactly these nets."""
        if not all(want):
            check(False, "%s: all pins are connected" % label, str(want))
            return None
        good = [c for c in connectors if c not in claimed
                and sorted(map(str, conn_nets[c].values())) == sorted(want)]
        if not check(len(good) == 1, "%s lands in one %d-hole wire group" % (label, len(want)),
                     "groups carrying exactly %s: %s" % (want, good)):
            return None
        claimed[good[0]] = label
        return good[0]

    def via_connector(dev, names, label):
        return via_group([netof(dev, n) for n in names], label)

    signals = {}

    def signal(label, ardu):
        """Net on the Uno pin the firmware uses for `label`."""
        nums = arduino_numbers(uno, ardu)
        nets = [nl.net(u, n) for n in nums if nl.net(u, n)]
        ok = check(nums and nets and len(set(nets)) == 1,
                   "%s: Uno pin %s (symbol pin %s) is connected" % (label, ardu if ardu[0] == "A" else "D" + ardu,
                                                                    "/".join(nums)))
        name = nets[0] if ok else None
        signals[label] = (ardu, nums, name)
        return name

    def reaches(label, name, dev, devpin, allowed_extra=()):
        """The Uno signal net arrives at the device pin."""
        p = pin(dev, devpin)
        got = nl.net(dev, p) if p else None
        check(name and got == name, "%s reaches %s pin %s" % (label, dev, devpin),
              "pin is on %s, signal is %s" % (got, name))
        if name:
            allowed = {(u, n) for n in arduino_numbers(uno, signals[label][0])}
            allowed |= {(dev, p)} | set(allowed_extra)
            members(name, allowed, label)

    def power(ref, name, rail, rname):
        check(netof(ref, name) == rail, "%s %s pin %s is on %s" % (kinds.get(ref), ref, name, rname),
              "on %s" % netof(ref, name))

    print("\n== play buttons ==")
    switches = {}
    for ref in by.get("switch", []):
        m = re.search(r"(\d)", nl.comps[ref]["value"])
        if m:
            switches[int(m.group(1))] = ref
    for i, ardu in enumerate(fw["buttons"][:4], 1):
        label = "BUTTON %d" % i
        name = signal(label, ardu)
        ref = switches.get(i)
        if not check(ref, "%s switch exists (value contains %d)" % (label, i)):
            continue
        sides = [nl.net(ref, p) for p in sorted(nl.comps[ref]["pins"])]
        ok = len(sides) == 2 and name in sides and logic in sides and name != logic
        check(ok, "%s: switch %s connects Uno pin and logic GND" % (label, ref), str(sides))
        if name:
            nums = arduino_numbers(uno, ardu)
            members(name, {(u, n) for n in nums} |
                    {(ref, p) for p in nl.comps[ref]["pins"] if nl.net(ref, p) == name}, label)
        check(len(nl.comps[ref]["pins"]) == 2, "%s: switch %s has two terminals" % (label, ref),
              str(nl.comps[ref]["pins"]))
        if ok:
            via_group([name, logic], label)

    print("\n== start button ==")
    s = one("start")
    reaches("START switch", signal("START switch", fw["buttons"][4]), s, "SW")
    reaches("START LED", signal("START LED", fw["START_LED_PIN"]), s, "LED+")
    if s:
        power(s, "COM", logic, "logic GND")
        via_connector(s, ["SW", "COM", "LED+"], "START button")

    print("\n== NeoPixel strips ==")
    for colour, ardu in fw["strips"]:
        label = "%s strip data" % colour
        name = signal(label, ardu)
        refs = [r for r in by.get("strip", []) if colour in nl.comps[r]["value"].upper()]
        if not check(len(refs) == 1, "exactly one %s strip" % colour, str(refs)):
            continue
        ref = refs[0]
        value = nl.comps[ref]["value"]
        check(("%dpx" % fw["pixels"]) in value.replace(" ", "") + nl.comps[ref]["part"],
              "%s strip is a %d-pixel strip" % (colour, fw["pixels"]), value)
        m = re.search(r"\(D(\d+)\)", value)
        if m:
            check(m.group(1) == ardu, "%s strip value text names D%s" % (colour, ardu), value)
        reaches(label, name, ref, "DIN")
        power(ref, "5V", v5, "+5V")
        power(ref, "GND", load, "load GND")
        check(netof(ref, "DOUT") is None, "%s strip DOUT is not connected (no chaining)" % colour)
        via_connector(ref, ["5V", "DIN", "GND"], "%s strip" % colour)

    print("\n== DFPlayer and speaker ==")
    df = one("dfplayer")
    if df:
        for name, num in DFPLAYER_PINOUT.items():
            check(nl.comps[df]["pins"].get(num) == name, "DFPlayer module pin %s is %s" % (num, name),
                  str(nl.comps[df]["pins"].get(num)))
        check(nl.net(df, DFPLAYER_GND) == logic, "DFPlayer module pin 7 is on logic GND",
              str(nl.net(df, DFPLAYER_GND)))
        check(nl.net(df, DFPLAYER_GND2) in (None, logic),
              "DFPlayer module pin 10 (internal GND) is open or on logic GND",
              str(nl.net(df, DFPLAYER_GND2)))
        power(df, "VCC", v5, "+5V")
        via_group([v5, netof(df, "RX"), netof(df, "TX"), logic], "DFPlayer")
        used = set(DFPLAYER_PINOUT.values()) | {DFPLAYER_GND, DFPLAYER_GND2}
        stray = {p: nl.net(df, p) for p in nl.comps[df]["pins"] if p not in used and nl.net(df, p)}
        check(not stray, "unused DFPlayer pins are not connected", str(stray))
    reaches("MP3 TX->Uno RX", signal("MP3 TX->Uno RX", fw["MP3_RX_PIN"]), df, "TX")
    tx = signal("Uno TX->1k->MP3 RX", fw["MP3_TX_PIN"])
    rx = netof(df, "RX")
    series = [r for r in by.get("resistor", [])
              if {nl.net(r, "1"), nl.net(r, "2")} == {tx, rx} and tx and rx and tx != rx]
    check(tx and rx and tx != rx, "D%s is not wired straight to DFPlayer RX" % fw["MP3_TX_PIN"],
          "tx=%s rx=%s" % (tx, rx))
    if check(len(series) == 1, "one series resistor joins D%s to DFPlayer RX" % fw["MP3_TX_PIN"], str(series)):
        r = series[0]
        check(ohms(nl.comps[r]["value"]) == 1000, "series resistor %s is 1 kOhm" % r, nl.comps[r]["value"])
        sides = {nl.net(r, p): p for p in ("1", "2")}
        members(tx, {(u, n) for n in arduino_numbers(uno, fw["MP3_TX_PIN"])} | {(r, sides[tx])}, "Uno TX")
        members(rx, {(r, sides[rx]), (df, pin(df, "RX"))}, "DFPlayer RX")
    sp = one("speaker")
    if sp and df:
        spk = [netof(df, "SPK1"), netof(df, "SPK2")]
        lsn = [nl.net(sp, "1"), nl.net(sp, "2")]
        check(all(spk) and spk[0] != spk[1] and sorted(map(str, lsn)) == sorted(map(str, spk)),
              "speaker sits across DFPlayer SPK1/SPK2", "dfplayer %s speaker %s" % (spk, lsn))
        uno_nets = {nl.net(u, n) for n in uno}
        check(all(n and n not in uno_nets and n not in grounds | {v5} for n in spk),
              "SPK1/SPK2 never touch GND, +5V or any Uno pin", str(spk))
        for i, name in enumerate(spk, 1):
            if name:
                nodes = nl.nets.get(name, [])
                want = {(df, pin(df, "SPK%d" % i))} | \
                    {(sp, p) for p in ("1", "2") if nl.net(sp, p) == name}
                check(len(nodes) == 2 and set(nodes) == want,
                      "SPK%d connects only DFPlayer and speaker (off board, no board wiring)" % i,
                      nl.show(name))

    print("\n== motor driver and motor ==")
    d, m = one("driver"), one("motor")
    pulls = []
    for label, const, dpin in (("motor M1A", "MOTOR_M1A_PIN", "M1A"), ("motor M1B", "MOTOR_M1B_PIN", "M1B")):
        name = signal(label, fw[const])
        mine = [r for r in by.get("resistor", [])
                if name and {nl.net(r, "1"), nl.net(r, "2")} in ({name, logic}, {name, load})]
        for r in mine:
            check(ohms(nl.comps[r]["value"]) == 10000, "%s optional pull-down %s is 10 kOhm" % (label, r),
                  nl.comps[r]["value"])
        pulls += mine
        reaches(label, name, d, dpin, {(r, p) for r in mine for p in ("1", "2") if nl.net(r, p) == name})
    if d:
        power(d, "GND", logic, "logic GND")
        power(d, "VB-", load, "load GND")
        power(d, "VB+", v5, "+5V")
        via_connector(d, ["GND", "M1A", "M1B", "VB+", "VB-"], "MDD3A")
    if d and m:
        outs = [netof(d, "M1_OUT_A"), netof(d, "M1_OUT_B")]
        legs = [netof(m, "M+"), netof(m, "M-")]
        check(all(outs) and outs[0] != outs[1] and outs == legs,
              "MDD3A M1 outputs A/B go to motor M+/M-", "driver %s motor %s" % (outs, legs))
        for name, dp, mp in ((outs[0], "M1_OUT_A", "M+"), (outs[1], "M1_OUT_B", "M-")):
            if name:
                check(sorted(nl.nets[name]) == sorted([(d, pin(d, dp)), (m, pin(m, mp))]),
                      "%s connects only driver and motor (off board)" % dp, nl.show(name))
    others = [r for r in by.get("resistor", []) if r not in pulls and r not in series]
    check(not others, "no unexplained resistors", str([(r, nl.comps[r]["value"]) for r in others]))

    print("\n== servo and LCD ==")
    sv = one("servo")
    reaches("servo signal", signal("servo signal", fw["SERVO_PIN"]), sv, "PWM")
    if sv:
        power(sv, "V+", v5, "+5V")
        power(sv, "GND", load, "load GND")
        via_connector(sv, ["PWM", "V+", "GND"], "servo")
    lcd = one("lcd")
    reaches("LCD SDA", signal("LCD SDA", "A4"), lcd, "SDA")
    reaches("LCD SCL", signal("LCD SCL", "A5"), lcd, "SCL")
    if lcd:
        power(lcd, "VCC", v5, "+5V")
        power(lcd, "GND", logic, "logic GND")
        via_connector(lcd, ["SCL", "SDA", "VCC", "GND"], "Grove LCD")

    print("\n== power entry, Uno wires, links ==")
    via_group([v5, load], "5 V power input")
    via_group([nl.net(u, n) for n in uno if nl.net(u, n)], "Arduino Uno")
    for r in by.get("link", []):
        sides = {nl.net(r, p) for p in nl.comps[r]["pins"]}
        check(len(sides) == 1 and None not in sides, "wire link %s joins a single net" % r, str(sides))
    loose = [c for c in connectors if c not in claimed]
    check(not loose, "every wire landing group belongs to exactly one device",
          str({c: conn_nets[c] for c in loose}))
    for ref, k in sorted(kinds.items()):
        for p, name in sorted(nl.comps[ref]["pins"].items()):
            if k != "uno" and name in ("5V", "+5V", "VCC", "V+", "VB+") and nl.net(ref, p) != v5:
                check(False, "%s pin %s (%s) must be on +5V" % (ref, p, name), str(nl.net(ref, p)))
            if k != "uno" and name in ("GND", "VB-") and nl.net(ref, p) not in grounds:
                check(False, "%s pin %s (%s) must be on a ground net" % (ref, p, name), str(nl.net(ref, p)))

    print("\n== Uno pin usage and shorts ==")
    wanted = {n for _, nums, _ in signals.values() for n in nums} | set(gnd_pins) | {"5"}
    unexpected = {"%s(%s)" % (uno[n], n): nl.net(u, n) for n in uno if n not in wanted and nl.net(u, n)}
    check(not unexpected, "no unexpected Uno pin is connected", str(unexpected))
    for dpin in ("0", "1"):
        nums = arduino_numbers(uno, dpin)
        check(nums and all(nl.net(u, n) is None for n in nums), "D%s (USB serial) is free" % dpin)
    used = [(label, name) for label, (_, _, name) in signals.items() if name]
    dup = {}
    for label, name in used:
        dup.setdefault(name, []).append(label)
    shorted = {k: v for k, v in dup.items() if len(v) > 1 or k in grounds | {v5}}
    check(len(used) == len(signals) and not shorted,
          "all %d firmware signals are on separate nets, none on a rail" % len(signals), str(shorted))
    dangling = [nl.show(n) for n, nodes in nl.nets.items()
                if len(nodes) < 2 and not n.startswith("unconnected-")]
    check(not dangling, "no single-pin (dangling) nets", "; ".join(dangling))
    return kinds


def verify_pcb(path, nl, kinds, fw_buttons, uno_pins):
    import pcbnew

    print("\n== PCB %s ==" % path)
    board = pcbnew.LoadBoard(str(path))
    if not check(board is not None, "board file loads"):
        return
    fps = {}
    for f in board.GetFootprints():
        fps.setdefault(f.GetReference(), []).append(f)
    on_board = sorted(r for r, k in kinds.items() if k not in OFF_BOARD_KINDS)
    other = ["%s=%s" % (r, kinds[r]) for r in on_board if kinds[r] not in ON_BOARD_KINDS]
    check(not other, "netlist: only resistors, wire links and landing groups belong on the board",
          ", ".join(other))
    placed = ["%s=%s" % (r, k) for r, k in sorted(kinds.items()) if k in OFF_BOARD_KINDS and r in fps]
    check(not placed, "no module or switch has a footprint on the board", ", ".join(placed))

    for ref in on_board:
        if kinds[ref] == "mechanical" and ref not in fps:
            continue
        if not check(len(fps.get(ref, [])) == 1, "footprint %s (%s) is on the board once" % (ref, kinds[ref]),
                     "found %d" % len(fps.get(ref, []))):
            continue
        bad, seen = [], set()
        for pad in fps[ref][0].Pads():
            num = pad.GetNumber()
            got = pad.GetNetname()
            if not num:
                if got:
                    bad.append("unnumbered pad has net %s" % got)
                continue
            seen.add(num)
            want = nl.net(ref, num)
            if want is None:
                if got and not got.startswith("unconnected-"):
                    bad.append("pad %s is %s, netlist: unconnected" % (num, got))
            elif got != want:
                bad.append("pad %s is '%s', netlist: '%s'" % (num, got, want))
        missing = sorted(p for p in nl.comps[ref]["pins"] if nl.net(ref, p) and p not in seen)
        if missing:
            bad.append("no pad for connected pin(s) %s" % missing)
        check(not bad, "%s pad nets match the netlist" % ref, "; ".join(bad[:8]))

    # Footprints outside the netlist may only be board-only (e.g. the pads of
    # unused stripboard holes) and may only use netlist nets. Whether such a net
    # matches the copper strip it sits on is checked by verify_build.py.
    stray = []
    for ref, lst in fps.items():
        if ref in on_board:
            continue
        for f in lst:
            board_only = bool(f.GetAttributes() & pcbnew.FP_BOARD_ONLY)
            stray += ["%s.%s=%s" % (ref, p.GetNumber(), p.GetNetname()) for p in f.Pads()
                      if p.GetNetname() and not p.GetNetname().startswith("unconnected-")
                      and (not board_only or p.GetNetname() not in nl.nets)]
    check(not stray, "footprints outside the netlist are board-only and use netlist nets only",
          ", ".join(stray[:10]))

    def mm(p):
        return (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))

    uno_ref = next(r for r, k in kinds.items() if k == "uno")
    spots = []
    for r, k in sorted(kinds.items()):
        m = re.search(r"(\d)", nl.comps[r]["value"])
        if k != "switch" or not m or not 1 <= int(m.group(1)) <= len(fw_buttons):
            continue
        i = int(m.group(1))
        nets = {nl.net(uno_ref, n) for n in arduino_numbers(uno_pins, fw_buttons[i - 1])} - {None}
        # this button's own two-hole landing group (the Uno's group is far larger)
        xs = [mm(p.GetPosition())[0] for c in on_board
              if kinds[c] == "connector" and len(nl.comps[c]["pins"]) == 2 and c in fps
              for p in fps[c][0].Pads() if p.GetNetname() in nets]
        if len(xs) == 1:
            spots.append((i, xs[0]))
    xs = [x for _, x in sorted(spots)]
    check(len(spots) == 4 and xs == sorted(xs) and len(set(xs)) == 4,
          "play button 1-4 signal wires land left to right on the board", str(sorted(spots)))


def export_netlist():
    sch = PROJ / "alien-simon-says.kicad_sch"
    if not sch.exists():
        sys.exit("ERROR: schematic not found: %s" % sch)
    WORK.mkdir(parents=True, exist_ok=True)
    flipped = 0
    for src in sorted(PROJ.glob("*.kicad_sch")):
        text = src.read_text(encoding="utf-8")
        flipped += text.count("(on_board no)")
        (WORK / src.name).write_text(text.replace("(on_board no)", "(on_board yes)"),
                                     encoding="utf-8", newline="\n")
    for name in ["sym-lib-table", "fp-lib-table"] + [p.name for p in PROJ.glob("*.kicad_pro")]:
        if (PROJ / name).exists():
            shutil.copy2(PROJ / name, WORK / name)
    if (PROJ / "lib").is_dir():
        shutil.copytree(PROJ / "lib", WORK / "lib", dirs_exist_ok=True)
    out = WORK / "full.net"
    if out.exists():
        out.unlink()
    run = subprocess.run([str(CLI), "sch", "export", "netlist", "--format", "kicadsexpr",
                          "-o", str(out), str(WORK / sch.name)], capture_output=True, text=True)
    print((run.stdout + run.stderr).strip())
    if run.returncode or not out.exists():
        sys.exit("ERROR: kicad-cli netlist export failed (%d)" % run.returncode)
    print("exported %s (%d on_board flags switched on in the copy)" % (out, flipped))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("netlist", nargs="?", default=str(WORK / "full.net"))
    ap.add_argument("--export", action="store_true", help="export the netlist from the schematic first")
    ap.add_argument("--pcb", help="also check this .kicad_pcb")
    args = ap.parse_args()
    path = export_netlist() if args.export else Path(args.netlist)
    if not path.exists():
        sys.exit("ERROR: netlist not found: %s (use --export)" % path)
    fw, uno = parse_firmware(), uno_symbol_pins()
    print("netlist : %s" % path)
    print("firmware: buttons %s, start LED %s, servo D%s, motor D%s/%s, MP3 RX D%s TX D%s, strips %s"
          % (fw["buttons"], fw["START_LED_PIN"], fw["SERVO_PIN"], fw["MOTOR_M1A_PIN"], fw["MOTOR_M1B_PIN"],
             fw["MP3_RX_PIN"], fw["MP3_TX_PIN"],
             " ".join("%s=D%s" % s for s in fw["strips"])))
    nl = Netlist(path)
    kinds = verify_netlist(nl, fw, uno)
    if args.pcb:
        verify_pcb(Path(args.pcb), nl, kinds, fw["buttons"][:4], uno)
    failed = results.count(False)
    print("\nSUMMARY: %d passed, %d failed, %d assertions -> %s"
          % (results.count(True), failed, len(results), "FAIL" if failed else "PASS"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
