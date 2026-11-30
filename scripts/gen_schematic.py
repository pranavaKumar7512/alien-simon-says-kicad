"""Writes the schematic, the "alien" symbol library, sym-lib-table and the
schematic outputs (PDF, SVG, ERC report) from design.py.

Run (from the project folder):
    "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/gen_schematic.py

No part reference, connector name or position of design.py is written here:
  * every part goes to the sheet region named by its "block";
  * each module in design.WIRES / DIRECT_WIRES is drawn with real wires to its
    landing group, with the wire colours and the stripboard hole names;
  * the Uno region, the link list, the track cuts and the bus wires come from
    design.wire_list(), LINKS, CUTS and BUS_WIRES.
Only the region rectangles and the note texts below are schematic-layout data.
A design.py shape without a drawing rule stops the build with an assertion.

kicad-cli always works on a copy in out/work-sch/run/, so it can never create or
rewrite the project's .kicad_pro.
"""
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as d  # noqa: E402

ROOT_DIR = os.path.dirname(HERE)
OUT = os.path.join(ROOT_DIR, "out")
RUN = os.path.join(OUT, "work-sch", "run")
KICAD = "C:/Program Files/KiCad/10.0"
KICAD_CLI = KICAD + "/bin/kicad-cli.exe"
SYM_DIR = KICAD + "/share/kicad/symbols"
SCH_NAME = d.PROJECT + ".kicad_sch"
PARTS = d.parts_by_ref()
NETS = d.nets()
POWER_NETS = ("+5V", "GND")  # drawn with power symbols instead of labels
UNO_SYMBOL = "MCU_Module:Arduino_UNO_R3"
PARTS_BLOCK = {p["ref"]: p["block"] for p in d.PARTS}

# --------------------------------------------------------------------------
# sheet layout data (A2 landscape): region name -> (title, x1, y1, x2, y2)
# region names are the part "block"s of design.py, plus "notes"
# --------------------------------------------------------------------------
REGIONS = {
    "leds": ("LED STRIPS", 12.7, 12.7, 190.5, 195.58),
    "power": ("POWER", 12.7, 198.12, 190.5, 281.94),
    "links": ("STRIPBOARD LINKS AND CUTS", 12.7, 284.48, 190.5, 406.4),
    "uno": ("ARDUINO UNO R3", 193.04, 12.7, 386.08, 241.3),
    "controls": ("PLAY + START CONTROLS", 193.04, 243.84, 386.08, 345.44),
    "notes": ("BUILD NOTES", 193.04, 347.98, 386.08, 406.4),
    "audio": ("AUDIO", 388.62, 12.7, 581.66, 137.16),
    "display": ("LCD DISPLAY", 388.62, 139.7, 581.66, 215.9),
    "motion": ("SERVO + MOTOR", 388.62, 218.44, 581.66, 373.38),
}

_UNO_HOLE = {}  # net -> hole of the Uno wire on that net
for _w in d.wire_list():
    if PARTS_BLOCK.get(_w["j"]) == "uno":
        _UNO_HOLE[_w["net"]] = _w["hole_name"]

# region -> [(text, size)]
NOTES = {
    "leds": [("DOUT unused: the strips are not chained.", 1.5)],
    "uno": [("Net labels with the same name are connected (they join every region).\n"
             "The Uno sits beside the board. Leave VIN and the Uno barrel jack empty.", 1.5)],
    "display": [("LCD I2C address 0x3E.", 1.5)],
    "motion": [("Motor leads go straight to the MDD3A output terminals (never through the board).\n"
                "Motor encoder leads and MDD3A 5VO stay unconnected.", 1.8)],
    "power": [("No fuse and no bulk capacitor (owner's decision): a short circuit lets the\n"
               "supply push its full current through the wiring.", 1.8),
              ("GND_LOAD (hole %s strip) and GND_LOGIC (hole %s strip) are separate on the board:\n"
               "they join inside the Uno (common GND pins) and inside the MDD3A (GND = VB-)."
               % (_UNO_HOLE.get("GND_LOAD", "?"), _UNO_HOLE.get("GND_LOGIC", "?")), 1.5)],
    "links": [("Links: insulated wire, component side.\n"
               "Bus wires: copper (under) side.\n"
               "Hole names are seen from the component\n"
               "side - mirrored when the board is flipped.", 1.5)],
    "controls": [("Play buttons: 2 legs, off the board, one signal and one ground wire each,\n"
                  "no resistors (INPUT_PULLUP). Start button: 3 wires, the LED shares the common,\n"
                  "no resistor on its LED.", 1.5)],
    "audio": [("DFPlayer sits beside the board. The speaker wires go straight to its SPK pins\n"
               "(never through the board). R1 stays on the board.", 1.5)],
    "notes": [
        ("DESIGN ONLY - NO POWER-UP APPROVAL.\nSee ../alien-simon-says/README.md before energising.", 2.2),
        ("Stripboard %g x %g mm: copper strips run along the %g mm side; each row is one strip."
         % (d.BOARD_W, d.BOARD_H, d.BOARD_W), 1.5),
        ("Hole name = row letters (%s..%s, top to bottom) + column (1..%d, left to right), e.g. %s."
         % (d.ROW_LETTERS[0], d.ROW_LETTERS[d.ROWS - 1], d.COLS, d.hole_name((9, 0))), 1.5),
        ("5 V single supply: never plug USB (or the Uno barrel jack) while it is on.", 1.8),
        ("No fuse and no bulk capacitor (owner's decision).", 1.5),
        ("Wiring only: the one part soldered on the board is R1.", 1.5),
        ("Start button has 3 wires, no resistor on its LED.", 1.5),
        ("Motor leads go straight to the MDD3A output terminals.", 1.5),
        ("GND_LOAD and GND_LOGIC join inside the Uno and inside the MDD3A.", 1.5),
        ("\"hole X\" beside a pin = where that wire end or part lead is soldered.", 1.5),
    ],
}

# what the firmware does with each net (refs on the net are appended automatically)
NET_USE = {
    "+5V": "5 V rail powers the Uno", "GND_LOAD": "load ground to the Uno",
    "GND_LOGIC": "logic ground to the Uno",
    "NEO_RED": "red strip data", "NEO_GREEN": "green strip data",
    "NEO_BLUE": "blue strip data", "NEO_YELLOW": "yellow strip data",
    "BTN1": "play button 1", "BTN2": "play button 2", "BTN3": "play button 3", "BTN4": "play button 4",
    "START_SW": "Start button switch", "START_LED": "Start button ring light",
    "SERVO_PWM": "servo signal (Timer1)", "MOTOR_M1A": "motor driver M1A", "MOTOR_M1B": "motor driver M1B",
    "MP3_TX": "Uno RX <- DFPlayer TX", "UNO_D11": "Uno TX -> 1k -> DFPlayer RX",
    "MP3_RX": "DFPlayer RX, after the 1k",
    "LCD_SDA": "LCD I2C data", "LCD_SCL": "LCD I2C clock",
}
NET_USE_NO_REFS = ("+5V", "GND_LOAD", "GND_LOGIC")


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def num(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def q(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def grid(*vals):
    for v in vals:
        r = v / 1.27
        assert abs(r - round(r)) < 1e-6, "off the 1.27 mm grid: %r" % v


def pt(x, y):
    x, y = round(x, 4), round(y, 4)
    grid(x, y)
    return (x, y)


def snap(v):
    return round(round(v / 1.27) * 1.27, 4)


def snap_up(v):
    import math
    return round(math.ceil(v / 1.27 - 1e-6) * 1.27, 4)


def G(n):
    """n steps of 2.54 mm"""
    return round(n * 2.54, 4)


def natural(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", ref)]


def font(size, bold=False, italic=False):
    return "(font (size %s %s)%s%s)" % (
        num(size), num(size), " (bold yes)" if bold else "", " (italic yes)" if italic else "")


def text_box(s, x, y, size, just):
    """approximate extents of a text; just is a KiCad justify string"""
    lines = s.split("\n")
    w = max(len(t) for t in lines) * size * 0.92
    h = size * (1.0 + 1.62 * (len(lines) - 1))
    words = (just or "").split()
    x1 = x if "left" in words else x - w if "right" in words else x - w / 2
    y1 = y - h if "bottom" in words else y if "top" in words else y - h / 2
    return (x1, y1, x1 + w, y1 + h)


# --------------------------------------------------------------------------
# custom symbol library
# --------------------------------------------------------------------------
def _sides(left, right=()):
    out = {n: ("L", y) for n, y in left}
    out.update({n: ("R", y) for n, y in right})
    return out


# preferred geometry: name -> (reference prefix, width, top, bottom, {pin: (side, y)})
GEOM = {
    # wired pins top to bottom on the left; speaker pins (2.54 apart) on the right
    "DFPlayer_Mini": ("U", 25.4, 25.4, -33.02, _sides(
        [("1", 20.32), ("2", 10.16), ("3", 0), ("7", -10.16), ("4", -20.32), ("5", -27.94)],
        [("6", 20.32), ("8", 17.78), ("9", 10.16), ("10", 5.08), ("11", 0), ("12", -5.08),
         ("13", -10.16), ("14", -15.24), ("15", -20.32), ("16", -25.4)])),
    "NeoPixel_Strip_6px": ("STR", 20.32, 13.97, -13.97, _sides(
        [("1", 10.16), ("2", 0), ("3", -10.16)], [("4", 0)])),
    "Grove_LCD_16x2": ("DS", 25.4, 24.13, -24.13, _sides(
        [("1", 19.05), ("2", 6.35), ("3", -6.35), ("4", -19.05)])),
    "Button_Illuminated_3W": ("SW", 20.32, 17.78, -17.78, _sides(
        [("1", 12.7), ("2", 0), ("3", -12.7)])),
    "MDD3A_Driver": ("U", 30.48, 30.48, -35.56, _sides(
        [("1", 25.4), ("2", 12.7), ("3", 0), ("4", -17.78), ("5", -30.48)],
        [("6", 5.08), ("7", -7.62)])),
    "Motor_FIT0458": ("M", 15.24, 11.43, -11.43, _sides([("1", 6.35), ("2", -6.35)])),
    "Servo_FS5106B": ("M", 17.78, 17.78, -17.78, _sides([("1", 12.7), ("2", 0), ("3", -12.7)])),
    "Barrel_Breakout": ("PS", 20.32, 11.43, -11.43, _sides([("1", 6.35), ("2", -6.35)])),
    "SW_Push_2W": ("SW", 15.24, 3.81, -3.81, _sides([("1", 1.27), ("2", -1.27)])),
    "Wire_Link": ("W", 10.16, 2.54, -2.54, _sides([("1", 0)], [("2", 0)])),
}
PIN_LEN = 2.54


def geometry(name):
    """GEOM entry if it still matches design.py, else an automatic clean box"""
    pins = d.CUSTOM_SYMBOLS[name]["pins"]
    g = GEOM.get(name)
    if g and {p[0]: p[3] for p in pins} == {n: side for n, (side, _y) in g[4].items()}:
        return g
    pos, half = {}, 0
    for side in ("L", "R"):
        col = [p[0] for p in pins if p[3] == side]
        for i, n in enumerate(col):
            y = ((len(col) - 1) / 2.0 - i) * 7.62
            pos[n] = (side, round(y, 4))
            half = max(half, abs(y))
    assert len(pos) == len(pins), "automatic geometry supports L/R pins only: " + name
    users = [p["ref"] for p in d.PARTS if p["symbol"] == "alien:" + name]
    prefix = re.match(r"[A-Za-z]*", users[0]).group(0) if users else "U"
    return (prefix, 25.4, round(half + 5.08, 4), round(-half - 5.08, 4), pos)


def custom_symbol(name, libname=None):
    """S-expression of one custom symbol (indented one tab)."""
    spec = d.CUSTOM_SYMBOLS[name]
    prefix, w, top, bot, pos = geometry(name)

    def prop(key, val, x, y, hide=False):
        return ('\t\t(property %s %s\n\t\t\t(at %s %s 0)\n%s\t\t\t(show_name no)\n'
                '\t\t\t(do_not_autoplace no)\n\t\t\t(effects %s)\n\t\t)'
                % (q(key), q(val), num(x), num(y), "\t\t\t(hide yes)\n" if hide else "", font(1.27)))

    lines = [
        "\t(symbol %s" % q(libname or name),
        "\t\t(pin_names (offset 1.016))",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(duplicate_pin_numbers_are_jumpers no)",
        prop("Reference", prefix, 0, top + 2.54),
        prop("Value", name, 0, bot - 2.54),
        prop("Footprint", "", 0, 0, True),
        prop("Datasheet", "", 0, 0, True),
        prop("Description", spec["desc"], 0, 0, True),
        "\t\t(symbol %s" % q(name + "_0_1"),
        "\t\t\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type default)) (fill (type background)))"
        % (num(-w / 2), num(top), num(w / 2), num(bot)),
        "\t\t)",
        "\t\t(symbol %s" % q(name + "_1_1"),
    ]
    for number, pname, etype, side in spec["pins"]:
        y = pos[number][1]
        x = (-w / 2 - PIN_LEN) if side == "L" else (w / 2 + PIN_LEN)
        grid(x, y)
        lines.append(
            "\t\t\t(pin %s line (at %s %s %d) (length %s) (name %s (effects %s)) (number %s (effects %s)))"
            % (etype, num(x), num(y), 0 if side == "L" else 180, num(PIN_LEN),
               q(pname), font(1.27), q(number), font(1.27)))
    lines += ["\t\t)", "\t\t(embedded_fonts no)", "\t)"]
    return "\n".join(lines)


def symbol_library():
    return ('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n'
            '\t(generator_version "10.0")\n%s\n)\n'
            % "\n".join(custom_symbol(n) for n in d.CUSTOM_SYMBOLS))


# --------------------------------------------------------------------------
# lib_symbols for the schematic
# --------------------------------------------------------------------------
PIN_RE = re.compile(
    r'\(pin\s+(\w+)\s+\w+\s*\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\).*?'
    r'\(name\s+"((?:[^"\\]|\\.)*)".*?\(number\s+"([^"]+)"', re.S)
_LIBCACHE = {}


def _sexpr_end(text, i):
    depth, instr = 0, False
    while True:
        c = text[i]
        if instr:
            if c == "\\":
                i += 1
            elif c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1


def lib_symbol(libid):
    """dict(text, pins {n: (x, y, angle, type, name)}, desc, ext) for "Library:Name"."""
    if libid in _LIBCACHE:
        return _LIBCACHE[libid]
    lib, name = libid.split(":")
    if lib == "alien":
        block = custom_symbol(name, libid)
    else:
        with open("%s/%s.kicad_sym" % (SYM_DIR, lib), encoding="utf-8") as f:
            text = f.read()
        m = re.search(r'^\t\(symbol "%s"[ \t]*$' % re.escape(name), text, re.M)
        assert m, "stock symbol not found: " + libid
        block = text[m.start():_sexpr_end(text, m.start() + 1)]
        assert "(extends " not in block, libid + " uses extends: flattening not implemented"
        block = block.replace('(symbol "%s"' % name, '(symbol "%s"' % libid, 1)
    pins = {pm.group(6): (float(pm.group(2)), float(pm.group(3)), int(float(pm.group(4))) % 360,
                          pm.group(1), pm.group(5)) for pm in PIN_RE.finditer(block)}
    desc = re.search(r'\(property "Description" "((?:[^"\\]|\\.)*)"', block)
    pts = [(p[0], p[1]) for p in pins.values()]
    for key in ("start", "end", "xy"):
        pts += [(float(a), float(b)) for a, b in re.findall(r"\(%s (-?[\d.]+) (-?[\d.]+)\)" % key, block)]
    for a, b, r in re.findall(r"\(center (-?[\d.]+) (-?[\d.]+)\)\s*\(radius ([\d.]+)\)", block):
        pts += [(float(a) - float(r), float(b) - float(r)), (float(a) + float(r), float(b) + float(r))]
    ext = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    _LIBCACHE[libid] = dict(text="\n".join("\t" + ln for ln in block.split("\n")), pins=pins,
                            desc=desc.group(1) if desc else "", ext=ext)
    return _LIBCACHE[libid]


# --------------------------------------------------------------------------
# schematic primitives
# --------------------------------------------------------------------------
class Sheet:
    def __init__(self):
        self.items = []
        self.used = []
        self.wires = []
        self.boxes = []  # (x1, y1, x2, y2, what) of texts and symbols
        self.placed = {}  # ref -> {pin: point}
        self.done = set()  # (ref, pin) wired
        self.labels = set()
        self.count = {}

    def uid(self, kind):
        self.count[kind] = self.count.get(kind, 0) + 1
        return d.uid("sch:%s:%d" % (kind, self.count[kind]))

    def box(self, b, what):
        self.boxes.append((b[0], b[1], b[2], b[3], what))

    def extents(self):
        xs = [b[0] for b in self.boxes] + [b[2] for b in self.boxes] + [p[0] for w in self.wires for p in w]
        ys = [b[1] for b in self.boxes] + [b[3] for b in self.boxes] + [p[1] for w in self.wires for p in w]
        return (min(xs), min(ys), max(xs), max(ys))

    # ----- graphics -----
    def text(self, s, x, y, size=1.27, just="left bottom", bold=False, italic=False):
        self.box(text_box(s, x, y, size, just), "text " + s.split("\n")[0])
        self.items.append(
            "\t(text %s\n\t\t(exclude_from_sim no)\n\t\t(at %s %s 0)\n\t\t(effects %s%s)\n\t\t(uuid %s)\n\t)"
            % (q(s), num(x), num(y), font(size, bold, italic),
               " (justify %s)" % just if just else "", q(self.uid("text"))))

    def region(self, title, x1, y1, x2, y2):
        self.items.append(
            "\t(rectangle\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(stroke (width 0.35) (type default))\n"
            "\t\t(fill (type none))\n\t\t(uuid %s)\n\t)"
            % (num(x1), num(y1), num(x2), num(y2), q(self.uid("rect"))))
        self.text(title, x1 + 2.54, y1 + 7.62, 3.5, bold=True)

    def table(self, x, y, widths, rowh, rows):
        cells = []
        for r, row in enumerate(rows):
            cx = x
            for c, val in enumerate(row):
                cells.append(
                    "\t\t\t(table_cell %s (exclude_from_sim no) (at %s %s 0) (size %s %s)\n"
                    "\t\t\t\t(margins 0.9525 0.9525 0.9525 0.9525) (span 1 1) (fill (type none))\n"
                    "\t\t\t\t(effects %s (justify left)) (uuid %s))"
                    % (q(val), num(cx), num(y + r * rowh), num(widths[c]), num(rowh),
                       font(1.5, bold=(r == 0)), q(self.uid("cell"))))
                cx += widths[c]
        self.box((x, y, x + sum(widths), y + rowh * len(rows)), "table")
        stroke = "(stroke (width 0) (type solid))"
        self.items.append(
            "\t(table\n\t\t(column_count %d)\n\t\t(border (external yes) (header yes) %s)\n"
            "\t\t(separators (rows yes) (cols yes) %s)\n\t\t(column_widths %s)\n\t\t(row_heights %s)\n"
            "\t\t(cells\n%s\n\t\t)\n\t)"
            % (len(widths), stroke, stroke, " ".join(map(num, widths)),
               " ".join([num(rowh)] * len(rows)), "\n".join(cells)))

    # ----- connectivity -----
    def wire(self, *pts):
        pts = [pt(*p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            assert a[0] == b[0] or a[1] == b[1], "diagonal wire %s %s" % (a, b)
            self.wires.append((a, b))
            self.items.append(
                "\t(wire\n\t\t(pts (xy %s %s) (xy %s %s))\n\t\t(stroke (width 0) (type default))\n"
                "\t\t(uuid %s)\n\t)" % (num(a[0]), num(a[1]), num(b[0]), num(b[1]), q(self.uid("wire"))))

    def junction(self, p):
        p = pt(*p)
        self.items.append("\t(junction\n\t\t(at %s %s)\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid %s)\n\t)"
                          % (num(p[0]), num(p[1]), q(self.uid("junction"))))

    def label(self, net, p, angle):
        p = pt(*p)
        self.labels.add(net)
        ln = len(net) * 1.2 + 3.0
        x, y = p
        self.box({0: (x, y - 1.2, x + ln, y + 1.2), 180: (x - ln, y - 1.2, x, y + 1.2),
                  90: (x - 1.2, y - ln, x + 1.2, y), 270: (x - 1.2, y, x + 1.2, y + ln)}[angle], "label " + net)
        self.items.append(
            "\t(global_label %s\n\t\t(shape passive)\n\t\t(at %s %s %d)\n\t\t(effects %s (justify %s))\n"
            "\t\t(uuid %s)\n\t\t(property \"Intersheetrefs\" \"${INTERSHEET_REFS}\"\n\t\t\t(at %s %s 0)\n"
            "\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects %s)\n\t\t)\n\t)"
            % (q(net), num(x), num(y), angle, font(1.27), "left" if angle in (0, 90) else "right",
               q(self.uid("label")), num(x), num(y), font(1.27)))

    def no_connects(self):
        for ref, part in PARTS.items():
            for pin, net in part["pins"].items():
                if net is None:
                    p = self.placed[ref][pin]
                    self.items.append("\t(no_connect\n\t\t(at %s %s)\n\t\t(uuid %s)\n\t)"
                                      % (num(p[0]), num(p[1]), q(d.uid("sch:nc:%s:%s" % (ref, pin)))))

    def pin(self, ref, pin):
        """position of a pin that is about to be wired"""
        assert PARTS[ref]["pins"][pin] is not None, (ref, pin)
        assert (ref, pin) not in self.done, "pin wired twice: %s.%s" % (ref, pin)
        self.done.add((ref, pin))
        return self.placed[ref][pin]

    # ----- symbols -----
    def _instance(self, libid, ref, uuid, x, y, angle, mirror, onboard, dnp, props, pins):
        out = ["\t(symbol", "\t\t(lib_id %s)" % q(libid),
               "\t\t(at %s %s %d)" % (num(x), num(y), angle)]
        if mirror:
            out.append("\t\t(mirror %s)" % mirror)
        out += ["\t\t(unit 1)", "\t\t(body_style 1)", "\t\t(exclude_from_sim no)", "\t\t(in_bom yes)",
                "\t\t(on_board %s)" % ("yes" if onboard else "no"),
                "\t\t(in_pos_files %s)" % ("yes" if onboard else "no"),
                "\t\t(dnp %s)" % ("yes" if dnp else "no"), "\t\t(uuid %s)" % q(uuid)]
        for key, val, px, py, hide, just, size in props:
            if not hide and val:
                self.box(text_box(val, px, py, size, just), "field %s %s" % (ref, val))
            out.append(
                "\t\t(property %s %s\n\t\t\t(at %s %s %d)\n%s\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n"
                "\t\t\t(effects %s%s)\n\t\t)"
                % (q(key), q(val), num(px), num(py), 90 if angle in (90, 270) else 0,
                   "\t\t\t(hide yes)\n" if hide else "", font(size), " (justify %s)" % just if just else ""))
        for p in pins:
            out.append("\t\t(pin %s (uuid %s))" % (q(p), q(d.uid("sch:pin:%s:%s" % (ref, p)))))
        out.append("\t\t(instances\n\t\t\t(project %s\n\t\t\t\t(path %s (reference %s) (unit 1))\n\t\t\t)\n\t\t)\n\t)"
                   % (q(d.PROJECT), q("/" + d.ROOT_UUID), q(ref)))
        self.items.append("\n".join(out))

    def _use(self, libid):
        if libid not in self.used:
            self.used.append(libid)
        return lib_symbol(libid)

    def place(self, ref, x, y, angle=0, mirror=None, ref_at=(0, -5.08), val_at=(0, 5.08), just=None):
        """place a design part; ref_at / val_at are offsets from the symbol origin"""
        part = PARTS[ref]
        x, y = pt(x, y)
        lib = self._use(part["symbol"])
        assert set(lib["pins"]) == set(part["pins"]), (ref, sorted(lib["pins"]), sorted(part["pins"]))
        pos = {n: transform((p[0], p[1]), x, y, angle, mirror) for n, p in lib["pins"].items()}
        assert ref not in self.placed
        self.placed[ref] = {n: pt(*p) for n, p in pos.items()}
        corners = [transform((cx, cy), x, y, angle, mirror)
                   for cx in (lib["ext"][0], lib["ext"][2]) for cy in (lib["ext"][1], lib["ext"][3])]
        self.box((min(c[0] for c in corners), min(c[1] for c in corners),
                  max(c[0] for c in corners), max(c[1] for c in corners)), "body " + ref)
        name = part["symbol"].split(":")[1]
        desc = part["desc"] or (d.CUSTOM_SYMBOLS[name]["desc"] if part["symbol"].startswith("alien:")
                                else lib["desc"])
        props = [
            ("Reference", ref, x + ref_at[0], y + ref_at[1], False, just, 1.524),
            ("Value", part["value"], x + val_at[0], y + val_at[1], False, just, 1.27),
            ("Footprint", part["footprint"] if part["on_board"] else "", x, y, True, None, 1.27),
            ("Datasheet", "", x, y, True, None, 1.27),
            ("Description", desc, x, y, True, None, 1.27),
        ]
        self._instance(part["symbol"], ref, d.sym_uuid(ref), x, y, angle, mirror,
                       part["on_board"], part["dnp"], props, sorted(lib["pins"], key=int))

    def power(self, kind, p, angle=0):
        """kind: "+5V", "GND" or "PWR_FLAG"; p = connection point"""
        x, y = pt(*p)
        libid = "power:" + kind
        self._use(libid)
        flag = kind == "PWR_FLAG"
        key = "#FLG" if flag else "#PWR"
        self.count[key] = self.count.get(key, 0) + 1
        ref = "%s%02d" % (key, self.count[key])
        down = (kind == "GND") != (angle == 180)
        vy = y + (1 if down else -1) * (5.842 if flag else 5.08 if down else 3.81)
        h = 2.8
        self.box((x - 1.3, y if down else y - h, x + 1.3, y + h if down else y), "power " + ref)
        props = [
            ("Reference", ref, x, y, True, None, 1.27),
            ("Value", kind, x, vy, False, None, 1.27),
            ("Footprint", "", x, y, True, None, 1.27),
            ("Datasheet", "", x, y, True, None, 1.27),
            ("Description", lib_symbol(libid)["desc"], x, y, True, None, 1.27),
        ]
        self._instance(libid, ref, d.uid("sch:power:" + ref), x, y, angle, None, True, False, props, ["1"])

    def render(self):
        libs = "\n".join(lib_symbol(i)["text"] for i in sorted(self.used))
        head = (
            '(kicad_sch\n\t(version 20260306)\n\t(generator "eeschema")\n\t(generator_version "10.0")\n'
            "\t(uuid %s)\n\t(paper \"A2\")\n\t(title_block\n\t\t(title %s)\n\t\t(date %s)\n\t\t(rev %s)\n"
            "\t\t(company %s)\n\t\t(comment 1 %s)\n\t\t(comment 2 %s)\n\t)\n\t(lib_symbols\n%s\n\t)"
            % (q(d.ROOT_UUID), q(d.TITLE), q(d.DATE), q(d.REVISION), q(d.COMPANY),
               q(("Crossed-out parts are DNP. " if any(p["dnp"] for p in d.PARTS) else "")
                 + "Parts without a footprint are off-board devices."),
               q("Generated by scripts/gen_schematic.py from scripts/design.py"), libs))
        return (head + "\n" + "\n".join(self.items)
                + '\n\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n')


def transform(p, x, y, angle, mirror):
    """library point -> sheet point"""
    sx, sy = p[0], -p[1]
    for _i in range(angle // 90):
        sx, sy = sy, -sx
    if mirror == "y":
        sx = -sx
    return (round(x + sx, 4), round(y + sy, 4))


# --------------------------------------------------------------------------
# classification
# --------------------------------------------------------------------------
def is_connector(ref):
    p = PARTS[ref]
    return p["on_board"] and p["symbol"].split(":")[0].startswith("Connector")


def hole(ref, pin, index=0):
    """printed hole name of an on-board pin"""
    return d.hole_name(PARTS[ref]["holes"][pin][index])


def holes(ref, pin):
    return " + ".join(d.hole_name(h) for h in PARTS[ref]["holes"][pin])


def pin_def(ref, pin):
    return lib_symbol(PARTS[ref]["symbol"])["pins"][pin]


def side_of(ref, pin):
    return {0: "L", 180: "R", 90: "B", 270: "T"}[pin_def(ref, pin)[2]]


def wires_to(block):
    """design.WIRES ending on a connector of this block:
    {connector: [(connector pin, module, module pin, colour name)]}"""
    out = {}
    for mref, mpin, jref, jpin, colr, _sec in d.WIRES:
        if PARTS[jref]["block"] == block:
            out.setdefault(jref, []).append((jpin, mref, mpin, d.COLOUR_NAMES[colr]))
    return {j: sorted(v, key=lambda t: int(t[0])) for j, v in sorted(out.items(), key=lambda kv: natural(kv[0]))}


def direct_wires(a, b):
    """design.DIRECT_WIRES from module a to module b: [(a pin, b pin, colour name)]"""
    out = []
    for ra, pa, rb, pb, colr, _sec in d.DIRECT_WIRES:
        if (ra, rb) == (a, b):
            out.append((pa, pb, d.COLOUR_NAMES[colr]))
        elif (rb, ra) == (a, b):
            out.append((pb, pa, d.COLOUR_NAMES[colr]))
    return out


def flag_nets():
    """nets that need a PWR_FLAG: power inputs with no power output"""
    out = []
    for net, nodes in NETS.items():
        types = {pin_def(r, p)[3] for r, p in nodes}
        if "power_in" in types and "power_out" not in types:
            out.append(net)
    return out


# --------------------------------------------------------------------------
# drawing units: each is a function(sheet) drawing around the origin
# --------------------------------------------------------------------------
HOLE_SIZE = 1.27


def hole_text(s, text, x, y, just="left", size=HOLE_SIZE):
    s.text(text, x, y, size, just, bold=True)


def label_len(net):
    return len(net) * 1.2 + 3.0


def place_default(s, ref, x, y, mirror=None, angle=0):
    """place a part with sensible reference / value positions"""
    sym = PARTS[ref]["symbol"]
    x1, y1, x2, y2 = lib_symbol(sym)["ext"]
    if sym == UNO_SYMBOL:
        s.place(ref, x, y, ref_at=(-12.7, -29.21), val_at=(-12.7, -26.67), just="right")
    elif is_connector(ref):
        pins = lib_symbol(sym)["pins"]
        first = -max(p[1] for p in pins.values())
        last = -min(p[1] for p in pins.values())
        s.place(ref, x, y, mirror=mirror, ref_at=(0, first - 3.81), val_at=(0, last + 3.81))
    elif angle in (90, 270):
        s.place(ref, x, y, angle=angle, ref_at=(0, -3.302), val_at=(0, 3.302))
    elif sym.startswith("alien:"):
        _p, _w, top, bot, _pos = geometry(sym.split(":")[1])
        s.place(ref, x, y, mirror=mirror, ref_at=(0, -top - 2.54), val_at=(0, -bot + 2.54))
    elif sym.startswith("Switch:"):
        s.place(ref, x, y, ref_at=(0, -5.08), val_at=(0, 2.54))
    elif sym.endswith(":Speaker") or sym == "Device:R":
        s.place(ref, x, y, ref_at=(x2 + 2.54, -y2), val_at=(x2 + 2.54, -y2 + 2.54), just="left")
    else:
        s.place(ref, x, y, ref_at=(0, -y2 - 2.54), val_at=(0, -y1 + 2.54))


def stub(s, ref, pin, dirx, length=5.08):
    """horizontal stub ending in a net label (or a power symbol); returns the pin point"""
    net = PARTS[ref]["pins"][pin]
    a = s.pin(ref, pin)
    e = (a[0] + dirx * length, a[1])
    if net in POWER_NETS:
        f = (e[0], e[1] + (-2.54 if net == "+5V" else 2.54))
        s.wire(a, e, f)
        s.power(net, f)
    else:
        s.wire(a, e)
        s.label(net, e, 180 if dirx < 0 else 0)
    return a


def landing_holes(s, ref):
    """hole name beside every pin of a mirrored landing group (wires leave to the right)"""
    for pin, net in PARTS[ref]["pins"].items():
        x, y = s.placed[ref][pin]
        hole_text(s, "hole " + hole(ref, pin), x - 9.4, y, "right")


CABLE_LEN = 71.12
SHORT_CABLE_LEN = 40.64  # two labelled wires only (the play buttons)


def is_short_cable(dev, wires):
    return len(PARTS[dev]["pins"]) == 2 and \
        not any(PARTS[dev]["pins"][w[1]] in POWER_NETS for w in wires)


def cable_unit(dev, conns, flags):
    """off-board device on the right, its landing group(s) on the left, real wires.
    conns = [(connector, [(connector pin, device pin, colour)])]"""
    def draw(s):
        place_default(s, dev, 0.0, 0.0)
        pins_at = s.placed[dev]
        used_y = [pins_at[m][1] for _c, w in conns for _cp, m, _col in w]
        top, bottom = min(used_y), max(used_y)
        pending = list(flags)
        for c, wires in conns:
            sides = {side_of(dev, m) for _cp, m, _col in wires}
            assert sides == {"L"}, "%s: cable pins must be on the left side" % dev
            xd = pins_at[wires[0][1]][0]
            xc = xd - (SHORT_CABLE_LEN if is_short_cable(dev, wires) else CABLE_LEN)
            cdef = lib_symbol(PARTS[c]["symbol"])["pins"]
            n = len(cdef)
            ts = [pins_at[m][1] for _cp, m, _col in wires]
            assert ts == sorted(ts), "%s -> %s: wires would cross" % (c, dev)
            if all(abs((t - ts[0]) - (int(w[0]) - int(wires[0][0])) * 2.54) < 0.01 for w, t in zip(wires, ts)):
                y0 = ts[0] - (int(wires[0][0]) - 1) * 2.54
            else:
                y0 = snap((ts[0] + ts[-1]) / 2 - (n - 1) * 1.27)
            place_default(s, c, xc - 5.08, y0 + cdef["1"][1], mirror="y")
            landing_holes(s, c)
            ups = [cp for cp, m, _c2 in wires if pins_at[m][1] < s.placed[c][cp][1] - 0.01]
            downs = [cp for cp, m, _c2 in wires if pins_at[m][1] > s.placed[c][cp][1] + 0.01][::-1]
            jog = {cp: xc + 5.08 + 2.54 * k for grp in (ups, downs) for k, cp in enumerate(grp)}
            for cp, m, col in wires:
                net = PARTS[c]["pins"][cp]
                a, b = s.pin(c, cp), s.pin(dev, m)
                pts = [a] + ([(jog[cp], a[1]), (jog[cp], b[1])] if cp in jog else []) + [b]
                low = abs(b[1] - bottom) < 0.01 and abs(b[1] - top) > 0.01
                taps = []  # (x, kind, dy)
                if net in POWER_NETS:
                    taps.append((xc + 40.64, "pwr", 2.54 if net == "GND" else -2.54))
                else:
                    taps.append((xc + 15.24, "label", 3.81 if low else -3.81))
                if net in pending:
                    pending.remove(net)
                    taps.append((xc + 38.1, "flag", 3.81 if low else -2.54))
                mids = sorted(t[0] for t in taps)
                s.wire(*(pts[:-1] + [(x, b[1]) for x in mids] + [b]))
                for x, kind, dy in taps:
                    j, end = (x, b[1]), (x, b[1] + dy)
                    s.junction(j)
                    s.wire(j, end)
                    if kind == "label":
                        s.label(net, end, 0)
                    elif kind == "pwr":
                        s.power(net, end)
                    else:
                        s.power("PWR_FLAG", end, 180 if dy > 0 else 0)
                s.text(col + " wire", b[0] - 1.27, b[1] - 0.4, 1.27, "right bottom", italic=True)
        assert not pending, "PWR_FLAG not placed: %s" % pending
        # modules wired straight to this one (never through the board)
        for other in sorted((r for r in PARTS if r != dev), key=natural):
            pairs = [p for p in direct_wires(dev, other) if side_of(dev, p[0]) == "R"]
            if not pairs:
                continue
            tmp = Sheet()
            place_default(tmp, dev, 0.0, 0.0)
            place_default(tmp, other, 254.0, 0.0)
            shifts = {round(tmp.placed[dev][a][1] - tmp.placed[other][b][1], 4) for a, b, _col in pairs}
            assert len(shifts) == 1, "%s -> %s: pin spacing differs" % (dev, other)
            right = max(s.placed[dev][a][0] for a, _b, _col in pairs)
            ox = snap_up(right + 35.56 - lib_symbol(PARTS[other]["symbol"])["ext"][0])
            place_default(s, other, ox, shifts.pop())
            order = sorted(pairs, key=lambda t: s.placed[dev][t[0]][1])
            for i, (a_pin, b_pin, col) in enumerate(order):
                net = PARTS[dev]["pins"][a_pin]
                a, b = s.pin(dev, a_pin), s.pin(other, b_pin)
                tx = snap(right + 7.62)
                dy = 3.81 if i == len(order) - 1 and i else -3.81
                s.wire(a, (tx, a[1]), b)
                s.junction((tx, a[1]))
                s.wire((tx, a[1]), (tx, a[1] + dy))
                s.label(net, (tx, a[1] + dy), 0)
                s.text(col + " wire", b[0] - 1.27, b[1] - 0.4, 1.27, "right bottom", italic=True)
    return draw


def supply_chain_unit(c, wires, flags):
    """a landing group fed by several modules, some through a two-pin series part,
    drawn left to right as one chain"""
    def series_of(mref, mpin):
        """(far pin of the series part, source module, source pin, colour) or None"""
        for ra, pa, rb, pb, colr, _sec in d.DIRECT_WIRES:
            for m, mp, o, op in ((ra, pa, rb, pb), (rb, pb, ra, pa)):
                if m == mref and mp != mpin and len(PARTS[m]["pins"]) == 2                         and PARTS[m]["symbol"].startswith("Device:"):
                    return mp, o, op, d.COLOUR_NAMES[colr]
        return None

    def draw(s):
        chains = [(cp, mref, mpin, col, series_of(mref, mpin)) for cp, mref, mpin, col in wires]
        sources = {ch[4][1] if ch[4] else ch[1] for ch in chains}
        assert len(sources) == 1, "%s: expected one supply module, got %s" % (c, sources)
        src = sources.pop()
        far = 101.6
        place_default(s, src, far + 12.7, 0.0, mirror="y")
        src_y = {p: s.placed[src][p][1] for p in PARTS[src]["pins"]}
        src_x = min(p[0] for p in s.placed[src].values())
        # connector: its first pin level with the first wire's source pin
        first = chains[0]
        y1 = src_y[first[4][2] if first[4] else first[2]]
        cdef = lib_symbol(PARTS[c]["symbol"])["pins"]
        place_default(s, c, -5.08, y1 + cdef["1"][1], mirror="y")
        landing_holes(s, c)
        pending = list(flags)
        for k, (cp, mref, mpin, col, series) in enumerate(chains):
            net = PARTS[c]["pins"][cp]
            a = s.pin(c, cp)
            y = src_y[series[2] if series else mpin]
            lead = [a] if abs(a[1] - y) < 0.01 else [a, (a[0] + 5.08, a[1]), (a[0] + 5.08, y)]
            up = -1 if k == 0 else 1  # first wire taps upwards, the others downwards
            taps = []  # (x, net, kind)
            if net in pending:
                pending.remove(net)
                taps.append((a[0] + 12.7, net, "flag"))
            taps.append((a[0] + 27.94, net, "power" if net in POWER_NETS else "label"))
            if series:
                mx = a[0] + 55.88
                far_pin, _o, src_pin, col2 = series
                # rotate so that the pin wired to the board faces left
                angle = 90 if pin_def(mref, mpin)[1] > pin_def(mref, far_pin)[1] else 270
                place_default(s, mref, mx, y, angle=angle)
                end = s.pin(mref, mpin)
                s.wire(*(lead + [(t[0], y) for t in taps] + [end]))
                s.text(col + " wire", end[0] - 1.27, y - 0.4, 1.27, "right bottom", italic=True)
                b, e = s.pin(mref, far_pin), s.pin(src, src_pin)
                snet = PARTS[mref]["pins"][far_pin]
                tx = b[0] + 7.62
                tail = [(tx, snet, "label")]
                if snet in pending:
                    pending.remove(snet)
                    tail.append((tx + 20.32, snet, "flag"))
                s.wire(*([b] + [(t[0], y) for t in tail] + [e]))
                taps += tail
                s.text(col2 + " wire", src_x - 1.27, y - 0.4, 1.27, "right bottom", italic=True)
            else:
                e = s.pin(src, mpin)
                s.wire(*(lead + [(t[0], y) for t in taps] + [e]))
                s.text(col + " wire", src_x - 1.27, y - 0.4, 1.27, "right bottom", italic=True)
            for x, tnet, kind in taps:
                j, end = (x, y), (x, y + up * (2.54 if kind != "label" else 3.81))
                s.junction(j)
                s.wire(j, end)
                if kind == "label":
                    s.label(tnet, end, 0)
                elif kind == "power":
                    s.power(tnet, end)
                else:
                    s.power("PWR_FLAG", end, 180 if up > 0 else 0)
        assert not pending, "PWR_FLAG not placed: %s" % pending
    return draw


def vertical_unit(ref):
    """vertical two-pin part: pin 1 on top, pin 2 below, hole names at the left"""
    def draw(s):
        place_default(s, ref, 0.0, 0.0)
        for pin in ("1", "2"):
            net = PARTS[ref]["pins"][pin]
            a = s.pin(ref, pin)
            up = -1 if pin == "1" else 1
            e = (a[0], a[1] + up * 2.54)
            s.wire(a, e)
            if net in POWER_NETS:
                s.power(net, e)
            else:
                s.label(net, e, 90 if up < 0 else 270)
            hole_text(s, "pin %s: hole %s" % (pin, hole(ref, pin)), a[0] - 3.81, a[1], "right")
    return draw


def lone_flags_unit(nets):
    def draw(s):
        for i, net in enumerate(nets):
            x = i * 30.48
            s.wire((x, 0.0), (x + 5.08, 0.0))
            if net in POWER_NETS:
                s.power(net, (x, 0.0))
            else:
                s.label(net, (x, 0.0), 180)
            s.power("PWR_FLAG", (x + 5.08, 0.0))
    return draw


def uno_unit(uno, conn):
    """Uno on the left, its landing group on the right, joined by net labels; the
    hole each Uno pin goes to is printed on both"""
    def draw(s):
        place_default(s, uno, 0.0, 0.0)
        rows = {w["pin"]: w for w in d.wire_list() if w["module"] == uno}
        used = sorted((p for p, n in PARTS[uno]["pins"].items() if n), key=int)
        sides = {p: side_of(uno, p) for p in used}
        column = {}
        for side, dirx in (("L", -1), ("R", 1)):
            mine = [p for p in used if sides[p] == side]
            longest = max([label_len(PARTS[uno]["pins"][p]) for p in mine] or [0])
            column[side] = 5.08 + longest + 1.9
            for p in mine:
                a = stub(s, uno, p, dirx)
                hole_text(s, "hole " + rows[p]["hole_name"], a[0] + dirx * column[side], a[1],
                          "left" if dirx > 0 else "right")
        for p in (p for p in used if sides[p] == "T"):
            net = PARTS[uno]["pins"][p]
            a = s.pin(uno, p)
            e = (a[0], a[1] - 2.54)
            s.wire(a, e)
            if net in POWER_NETS:
                s.power(net, e)
            else:
                s.label(net, e, 90)
            hole_text(s, "hole " + rows[p]["hole_name"], a[0] + 3.81, e[1] - 1.27, "left")
        low = sorted((p for p in used if sides[p] == "B"), key=lambda p: s.placed[uno][p][0])
        assert len(low) <= 2, "bottom pins of the Uno: only two fan-outs drawn"
        for i, p in enumerate(low):
            dirx = -1 if i == 0 else 1
            net = PARTS[uno]["pins"][p]
            a = s.pin(uno, p)
            m = (a[0], a[1] + 7.62)
            e = (a[0] + dirx * 7.62, m[1])
            s.wire(a, m, e)
            s.label(net, e, 180 if dirx < 0 else 0)
            hole_text(s, "hole " + rows[p]["hole_name"], e[0] + dirx * (label_len(net) + 1.9), e[1],
                      "left" if dirx > 0 else "right")
        # landing group
        right = max(s.placed[uno][p][0] for p in used if sides[p] == "R") + column["R"] + 9.0
        longest = max(label_len(n) for n in PARTS[conn]["pins"].values() if n)
        ox = snap_up(right + longest + 17.78)
        place_default(s, conn, ox, -2.54)
        by_hole = {w["jpin"]: w for w in rows.values()}
        for p in sorted(PARTS[conn]["pins"], key=int):
            a = stub(s, conn, p, -1)
            w = by_hole[p]
            hole_text(s, "hole %s  =  Uno %s" % (w["hole_name"], w["pin_name"]), ox + 3.81, a[1], "left")
    return draw


def uno_table_unit(uno):
    def run(s):
        rows = [("Uno pin", "Hole", "Wire colour", "Net", "Firmware use")]
        for w in sorted((w for w in d.wire_list() if w["module"] == uno), key=lambda w: int(w["jpin"])):
            others = sorted({r for r, _p in NETS[w["net"]] if r != uno and PARTS[r]["block"] not in ("uno", "links")},
                            key=natural)
            use = NET_USE.get(w["net"], "")
            if w["net"] not in NET_USE_NO_REFS:
                use = "%s (%s)" % (use, ", ".join(others))
            rows.append((w["pin_name"], w["hole_name"], w["colour_name"], w["net"], use.strip()))
        s.text("UNO WIRES: Uno pin -> stripboard hole (landing group %s)"
               % next(j for m, _p, j, _jp, _c, _s in d.WIRES if m == uno), 0.0, -2.54, 2.2, bold=True)
        s.table(0.0, 0.0, [G(7), G(6), G(10), G(13), G(30)], 4.572, rows)
    return run


def module_unit(ref, inline):
    """on-board module with labelled left pins; inline = [(module pin, series
    resistor, resistor pin facing the module)]"""
    def draw(s):
        place_default(s, ref, 0.0, 0.0)
        series = {t[0]: t for t in inline}
        for p in sorted((p for p, n in PARTS[ref]["pins"].items() if n), key=int):
            assert side_of(ref, p) == "L", "%s: used pins must be on the left" % ref
            net = PARTS[ref]["pins"][p]
            if p not in series:
                a = stub(s, ref, p, -1, 12.7)
            else:
                _m, res, near = series[p]
                far = "2" if near == "1" else "1"
                a = s.pin(ref, p)
                cx = snap(a[0] - 33.02)
                place_default(s, res, cx, a[1], angle=90 if near == "2" else 270)
                b = s.pin(res, near)
                tap = (a[0] - 12.7, a[1])
                s.wire(b, tap, a)
                s.junction(tap)
                s.wire(tap, (tap[0], tap[1] - 3.81))
                s.label(net, (tap[0], tap[1] - 3.81), 180)
                f = stub(s, res, far, -1, 12.7)
                hole_text(s, "hole " + hole(res, near), b[0] + 0.5, b[1] + 2.6, "left")
                hole_text(s, "hole " + hole(res, far), f[0] - 0.5, f[1] + 2.6, "right")
            hole_text(s, "hole " + hole(ref, p), a[0] - 0.6, a[1] - 0.3, "right bottom")
        # where the two socket headers go
        cols = {}
        for p, hs in PARTS[ref]["holes"].items():
            cols.setdefault(hs[0][0], []).append((hs[0][1], int(p), d.hole_name(hs[0])))
        parts = []
        for _c, v in sorted(cols.items()):
            v.sort()
            nums = [t[1] for t in v]
            parts.append("pins %d-%d in holes %s (top) to %s (bottom)" % (nums[0], nums[-1], v[0][2], v[-1][2]))
        bot = geometry(PARTS[ref]["symbol"].split(":")[1])[3]
        s.text("Socket: " + "\n             ".join(parts), 0.0, -bot + 6.35, 1.4, "top", bold=True)
    return draw


def series_resistors(ref):
    """series resistors that can be drawn on the left pins of module `ref`"""
    out = []
    for pin, net in sorted(PARTS[ref]["pins"].items(), key=lambda kv: int(kv[0])):
        if not net or net in POWER_NETS or side_of(ref, pin) != "L" or len(NETS[net]) != 2:
            continue
        for other, opin in NETS[net]:
            o = PARTS[other]
            if other != ref and o["symbol"] == "Device:R" and o["block"] == PARTS[ref]["block"] \
                    and not any(n in POWER_NETS for n in o["pins"].values()):
                out.append((pin, other, opin))
    return out


def two_pin_unit(ref, colour=None):
    """horizontal two-pin on-board part with its holes: button or wire link"""
    def draw(s):
        place_default(s, ref, 0.0, 0.0)
        widest = max(label_len(n) for n in PARTS[ref]["pins"].values() if n)
        for p, dirx in (("1", -1), ("2", 1)):
            net = PARTS[ref]["pins"][p]
            a = stub(s, ref, p, dirx)
            reach = 5.08 + (3.0 if net in POWER_NETS else widest) + 1.9
            word = "holes " if len(PARTS[ref]["holes"][p]) > 1 else "hole "
            text = word + holes(ref, p)
            hole_text(s, text, a[0] + dirx * reach, a[1], "left" if dirx > 0 else "right")
            if colour and dirx > 0:
                x = a[0] + reach + len(text) * HOLE_SIZE * 0.92 + 2.54
                s.text(colour + " wire", x, a[1], 1.27, "left", italic=True)
    return draw


def stack(draws, gap=3.81):
    """units one below the other, centred on x = 0"""
    def run(s):
        y = 0.0
        for draw in draws:
            x1, y1, x2, y2 = measure(draw)
            dx, dy = snap(-(x1 + x2) / 2), snap_up(y - y1)
            draw(Offset(s, dx, dy))
            y = dy + y2 + gap
    return run


def column_stack(draws, gap=3.81):
    """units one below the other, keeping their x origin (pins stay in columns)"""
    def run(s):
        y = 0.0
        for draw in draws:
            _x1, y1, _x2, y2 = measure(draw)
            dy = snap_up(y - y1)
            draw(Offset(s, 0.0, dy))
            y = dy + y2 + gap
    return run


def note_unit(items):
    def run(s):
        y = 0.0
        for text, size in items:
            s.text(text, 0.0, y, size, "left top", bold=size >= 1.8)
            y += size * (1.62 * (text.count("\n") + 1) + 0.7)
    return run


def table_unit(title, widths, rows):
    def run(s):
        s.text(title, 0.0, -2.0, 1.8, bold=True)
        s.table(0.0, 0.0, widths, 4.572, rows)
    return run


def cuts_unit():
    if not d.CUTS:
        return note_unit([("TRACK CUTS: none. Do not cut any strip.", 1.8)])
    rows = [("Circuit", "Cut the strip AT holes")]
    for key, title, _desc in d.SECTIONS:
        mine = [h for h, sec in d.CUTS if sec == key]
        if mine:
            lines = [" ".join(mine[i:i + 6]) for i in range(0, len(mine), 6)]
            rows += [("%s (%d)" % (title, len(mine)) if i == 0 else "", t) for i, t in enumerate(lines)]
    return table_unit("TRACK CUTS (%d)" % len(d.CUTS), [G(12), G(17)], rows)


def bus_unit():
    rows = [("From hole", "To hole", "Net")] + [(a, b, net) for a, b, net in d.BUS_WIRES]
    return table_unit("BUS WIRES (heavy tinned, copper side)", [G(8), G(8), G(13)], rows)


# --------------------------------------------------------------------------
# regions
# --------------------------------------------------------------------------
def measure(draw):
    s = Sheet()
    draw(s)
    return s.extents()


class Offset:
    """sheet proxy that adds (dx, dy) to every coordinate a unit uses"""

    def __init__(self, sheet, dx, dy):
        if isinstance(sheet, Offset):  # nested units: add up the offsets
            sheet, dx, dy = sheet.s, sheet.dx + dx, sheet.dy + dy
        self.s, self.dx, self.dy = sheet, dx, dy
        self.start = len(sheet.boxes), len(sheet.wires)

    def _p(self, p):
        return (round(p[0] + self.dx, 4), round(p[1] + self.dy, 4))

    @property
    def placed(self):
        outer = self

        class View(dict):
            def __getitem__(_s, ref):
                return {n: (round(x - outer.dx, 4), round(y - outer.dy, 4))
                        for n, (x, y) in outer.s.placed[ref].items()}
        return View()

    def text(self, t, x, y, *a, **k):
        self.s.text(t, x + self.dx, y + self.dy, *a, **k)

    def table(self, x, y, *a):
        self.s.table(x + self.dx, y + self.dy, *a)

    def wire(self, *pts):
        self.s.wire(*[self._p(p) for p in pts])

    def junction(self, p):
        self.s.junction(self._p(p))

    def label(self, net, p, angle):
        self.s.label(net, self._p(p), angle)

    def power(self, kind, p, angle=0):
        self.s.power(kind, self._p(p), angle)

    def pin(self, ref, pin):
        x, y = self.s.pin(ref, pin)
        return (round(x - self.dx, 4), round(y - self.dy, 4))

    def place(self, ref, x, y, **k):
        self.s.place(ref, x + self.dx, y + self.dy, **k)


def region_rows(block, flags):
    """the content of a region as rows of units (rows top to bottom)"""
    refs = sorted((r for r in PARTS if PARTS[r]["block"] == block), key=natural)
    notes = [note_unit(NOTES[block])] if block in NOTES else []
    uno = next((r for r in refs if PARTS[r]["symbol"] == UNO_SYMBOL), None)
    links = wires_to(block)
    if uno:
        conn = next(j for m, _p, j, _jp, _c, _s in d.WIRES if m == uno)
        return [[uno_unit(uno, conn)], [uno_table_unit(uno)]] + [[n] for n in notes]
    rows, cables, drawn = [], [], set()
    short = []  # narrow cable units, drawn two to a row
    for conn, wires in links.items():
        mods = {w[1] for w in wires}
        here = {PARTS[conn]["pins"][w[0]] for w in wires}
        mine = []
        if block == "power":  # this region takes the PWR_FLAGs
            here |= {n for _c, m, _p, _col in wires for r, _q, rb, _qb, _x, _y in d.DIRECT_WIRES
                     if r == m or rb == m for n in PARTS[m]["pins"].values()}
            mine = [n for n in flags if n in here]
            for n in mine:
                flags.remove(n)
        if len(mods) == 1:
            dev = mods.pop()
            cable = [(cp, mp, col) for cp, _m, mp, col in wires]
            (short if is_short_cable(dev, cable) else cables).append(
                cable_unit(dev, [(conn, cable)], mine))
            drawn.update([conn, dev] + [r for r in PARTS if direct_wires(dev, r)])
        else:
            cables.append(supply_chain_unit(conn, wires, mine))
            for _cp, m, _mp, _col in wires:
                drawn.add(m)
                drawn.update(r for r in PARTS if direct_wires(m, r))
            drawn.add(conn)
    modules, small = [], []
    for ref in refs:
        if ref in drawn:
            continue
        part = PARTS[ref]
        if part["on_board"] and len(part["pins"]) > 2:
            inline = series_resistors(ref)
            modules.append(module_unit(ref, inline))
            drawn.update([ref] + [t[1] for t in inline])
    for ref in refs:
        if ref in drawn:
            continue
        sym = PARTS[ref]["symbol"]
        assert PARTS[ref]["on_board"] and len(PARTS[ref]["pins"]) == 2, "no drawing rule for " + ref
        colour = next((d.COLOUR_NAMES[c] for r, _a, _b, _n, c, _s in d.LINKS if r == ref), None)
        small.append(vertical_unit(ref) if sym == "Device:R" else two_pin_unit(ref, colour))
    if block == "links":
        return [[column_stack(small, 2.54), stack([cuts_unit(), bus_unit()] + notes, 7.62)]]
    if block == "power":
        extra = list(small)
        if flags:
            extra.append(lone_flags_unit(tuple(flags)))
            del flags[:]
        rows = [[c] for c in cables] + ([extra] if extra else [])
    else:
        rows = [[u] for u in modules] + [short[i:i + 2] for i in range(0, len(short), 2)] \
            + [[c] for c in cables]
        per_row = 2
        rows += [small[i:i + per_row] for i in range(0, len(small), per_row)]
    return rows + [[n] for n in notes]


def compose(s, block, rows):
    """centre the rows in the block's region and spread them over the free height"""
    title, x1, y1, x2, y2 = REGIONS[block]
    s.region(title, x1, y1, x2, y2)
    start = len(s.boxes), len(s.wires)
    left, top, right, bottom = x1 + 1.27, y1 + 10.16, x2 - 1.27, y2 - 1.27
    sizes = [[measure(u) for u in row] for row in rows]
    heights = [max([e[3] - e[1] for e in row] or [0]) for row in sizes]
    free = bottom - top - sum(heights)
    print("region %-8s content %5.1f mm of %5.1f mm" % (block, sum(heights), bottom - top))
    gap = min(free / (len(rows) + 1), 10.16)
    assert gap >= 0.6, "%s: content does not fit its region (%.1f mm short)" % (block, -free)
    y = top + (free - gap * (len(rows) - 1)) / 2
    for row, ext, height in zip(rows, sizes, heights):
        widths = [e[2] - e[0] for e in ext]
        spare = right - left - sum(widths)
        assert spare >= 0, "%s: a row is %.1f mm too wide" % (block, -spare)
        inner = spare / (len(row) + 1)
        x = left + inner
        for draw, e, w in zip(row, ext, widths):
            draw(Offset(s, snap(x - e[0]), snap_up(y - e[1])))
            x += w + inner
        y += height + gap
    part = Sheet()
    part.boxes, part.wires = s.boxes[start[0]:], s.wires[start[1]:]
    if part.boxes:
        a = part.extents()
        assert a[0] >= x1 and a[1] >= y1 and a[2] <= x2 and a[3] <= y2, \
            "%s: content %s leaves its region" % (block, a)


def build():
    s = Sheet()
    flags = flag_nets()
    blocks = {p["block"] for p in d.PARTS}
    missing = blocks - set(REGIONS)
    assert not missing, "add a REGIONS entry for block(s): %s" % sorted(missing)
    # power comes first: it takes the PWR_FLAGs
    for block in sorted(REGIONS, key=lambda b: (b != "power", b)):
        compose(s, block, region_rows(block, flags))
    assert not flags, "no place found for PWR_FLAG on %s" % flags
    check(s)
    s.no_connects()
    return s


# --------------------------------------------------------------------------
# checks
# --------------------------------------------------------------------------
def check(s):
    for ref, part in PARTS.items():
        assert ref in s.placed, "not placed: " + ref
        for pin, net in part["pins"].items():
            assert (net is None) != ((ref, pin) in s.done), "pin wiring: %s.%s" % (ref, pin)
    for net in NETS:
        assert net in POWER_NETS or net in s.labels, "net has no label: " + net
    # no two wires may cross or overlap
    for i, (a, b) in enumerate(s.wires):
        for c, e in s.wires[i + 1:]:
            h1, h2 = a[1] == b[1], c[1] == e[1]
            if h1 == h2:
                k, m = (1, 0) if h1 else (0, 1)
                if a[k] == c[k]:
                    lo = max(min(a[m], b[m]), min(c[m], e[m]))
                    hi = min(max(a[m], b[m]), max(c[m], e[m]))
                    assert hi - lo < 1e-6, "overlapping wires %s %s / %s %s" % (a, b, c, e)
            else:
                (ha, hb), (va, vb) = ((a, b), (c, e)) if h1 else ((c, e), (a, b))
                inx = min(ha[0], hb[0]) - 1e-6 <= va[0] <= max(ha[0], hb[0]) + 1e-6
                iny = min(va[1], vb[1]) - 1e-6 <= ha[1] <= max(va[1], vb[1]) + 1e-6
                if inx and iny:
                    p = (va[0], ha[1])
                    assert p in (a, b, c, e), "crossing wires at %s" % (p,)


def overlaps(s):
    """approximate collisions: text/symbol box against box, and wire through box"""
    out = []
    for i, a in enumerate(s.boxes):
        for b in s.boxes[i + 1:]:
            w = min(a[2], b[2]) - max(a[0], b[0])
            h = min(a[3], b[3]) - max(a[1], b[1])
            ra, rb = a[4].split()[1:2], b[4].split()[1:2]
            same = ra == rb and {a[4].split()[0], b[4].split()[0]} <= {"body", "field", "power"}
            if w > 0.3 and h > 0.3 and not same:
                out.append("%s  <>  %s  (%.1f x %.1f) at %.0f,%.0f" % (a[4], b[4], w, h, a[0], a[1]))
    for (p, q_) in s.wires:
        for b in s.boxes:
            w = min(max(p[0], q_[0]), b[2] - 0.5) - max(min(p[0], q_[0]), b[0] + 0.5)
            h = min(max(p[1], q_[1]), b[3] - 0.5) - max(min(p[1], q_[1]), b[1] + 0.5)
            if w >= 0 and h >= 0:
                out.append("wire %s-%s  through  %s" % (p, q_, b[4]))
    return out


# --------------------------------------------------------------------------
# outputs
# --------------------------------------------------------------------------
def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def cli(*args):
    r = subprocess.run([KICAD_CLI] + list(args), cwd=RUN, capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    return r.returncode


def run_copy():
    """copy of the project files kicad-cli works on"""
    shutil.rmtree(RUN, ignore_errors=True)
    os.makedirs(RUN)
    for name in (SCH_NAME, "sym-lib-table", "fp-lib-table", d.PROJECT + ".kicad_pro"):
        src = os.path.join(ROOT_DIR, name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(RUN, name))
    for folder in os.listdir(ROOT_DIR):
        if folder == "lib" or folder.endswith(".pretty"):
            shutil.copytree(os.path.join(ROOT_DIR, folder), os.path.join(RUN, folder))
    pro = os.path.join(RUN, d.PROJECT + ".kicad_pro")
    if not os.path.exists(pro):  # project library tables load only with a project file
        write(pro, '{\n  "meta": { "filename": "%s.kicad_pro", "version": 3 }\n}\n' % d.PROJECT)


def export():
    run_copy()
    erc = cli("sch", "erc", "--severity-all", "--exit-code-violations", "-o",
              os.path.join(OUT, "erc.rpt"), SCH_NAME)
    assert cli("sch", "export", "pdf", "-o", os.path.join(OUT, "schematic.pdf"), SCH_NAME) == 0
    assert cli("sch", "export", "svg", "-o", os.path.join(RUN, "svg"), SCH_NAME) == 0
    shutil.copy(os.path.join(RUN, "svg", d.PROJECT + ".svg"), os.path.join(OUT, "schematic.svg"))
    return erc


def main():
    sheet = build()  # first, so a failing build leaves every output untouched
    write(os.path.join(ROOT_DIR, "lib", "alien.kicad_sym"), symbol_library())
    write(os.path.join(ROOT_DIR, "sym-lib-table"),
          '(sym_lib_table\n\t(version 7)\n\t(lib (name "alien")(type "KiCad")'
          '(uri "${KIPRJMOD}/lib/alien.kicad_sym")(options "")(descr "Alien Simon Says custom symbols"))\n)\n')
    write(os.path.join(ROOT_DIR, SCH_NAME), sheet.render())
    print("wrote %s: %d parts, %d nets" % (SCH_NAME, len(PARTS), len(NETS)))
    hits = overlaps(sheet)
    write(os.path.join(OUT, "work-sch", "overlaps.txt"), "".join(h + "\n" for h in hits))
    print("box overlap check: %d approximate hits (out/work-sch/overlaps.txt)" % len(hits))
    erc = export()
    print("ERC exit code", erc)
    return erc


if __name__ == "__main__":
    sys.exit(main())
