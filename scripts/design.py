"""Single source of truth for the Alien Simon Says KiCad project.

The game is HAND-WIRED on a 160 x 100 mm STRIPBOARD whose copper strips run
along the 160 mm side (user confirmed 2026-11-30). WIRING-ONLY variant: the
board carries wires, wire links, R1 and the holes where wires to off-board
modules and switches are soldered. Nothing else is soldered on it. There is no
fuse and no bulk capacitor (user decision). Every generator (symbols,
schematic, footprints, PCB, 3D models, docs, checks) imports this module.
Pure Python, no dependencies (KiCad Python 3.11 and system Python).

Electrical truth = the firmware in ../alien-simon-says (commit f84a469).
Strip pins: red D2, green D12, blue D4, yellow D3.

WORLD coordinates (all positions): millimetres, origin = top-left corner of the
protoboard seen from the component side, x right, y DOWN (KiCad screen), z up
from the board's top surface. The PCB generator adds BOARD_ORIGIN.
Rotation = KiCad footprint orientation, degrees, positive = counter-clockwise
on screen.

HOLES: (col, row). col 1..60 left to right; row 0..35 top to bottom, printed as
letters A..Z, AA..AJ. Hole name = row letters + column, e.g. "A9", "AI12".
Each row is one copper strip (on the underside), broken only at CUTS.
"""

import uuid

PROJECT = "alien-simon-says"
TITLE = "Alien Simon Says - stripboard build (wiring only)"
REVISION = "3.0"
DATE = "2026-11-30"
COMPANY = "NeoPixel Simon-says game - Arduino Uno R3"

# --------------------------------------------------------------------------
# Board
# --------------------------------------------------------------------------
BOARD_W, BOARD_H, BOARD_THICKNESS = 160.0, 100.0, 1.6
PITCH = 2.54
COLS, ROWS = 60, 36
HOLE_X0 = (BOARD_W - (COLS - 1) * PITCH) / 2      # x of column 1  (5.07)
HOLE_Y0 = (BOARD_H - (ROWS - 1) * PITCH) / 2      # y of row A     (5.55)
HOLE_DRILL, PAD_DIA, STRIP_WIDTH = 1.0, 1.8, 1.9
BOARD_ORIGIN = (110.0, 135.0)   # page position of world (0, 0) on an A3 PCB page
PCB_PAGE = "A3"

ROW_LETTERS = [chr(65 + i) for i in range(26)] + ["A" + chr(65 + i) for i in range(10)]


def row(letters):
    return ROW_LETTERS.index(letters)


def hole(name_or_col, r=None):
    """hole("AI12") or hole(12, 34) -> (col, row)."""
    if r is None:
        s = name_or_col
        i = 0
        while s[i].isalpha():
            i += 1
        return (int(s[i:]), row(s[:i]))
    return (name_or_col, r)


def hole_name(h):
    return "%s%d" % (ROW_LETTERS[h[1]], h[0])


def hole_xy(h):
    return (round(HOLE_X0 + (h[0] - 1) * PITCH, 3), round(HOLE_Y0 + h[1] * PITCH, 3))


_NS = uuid.uuid5(uuid.NAMESPACE_URL, "alien-simon-says-ki-cad")


def uid(key):
    """Deterministic UUID string, so schematic and PCB agree without talking."""
    return str(uuid.uuid5(_NS, key))


ROOT_UUID = uid("root-sheet")


def sym_uuid(ref):
    """UUID of the schematic symbol for `ref`. PCB footprint path = '/' + this."""
    return uid("symbol:" + ref)


# --------------------------------------------------------------------------
# Custom symbols (library nickname "alien", file lib/alien.kicad_sym)
# pins: (number, name, electrical_type, side)  side = L / R / T / B
# --------------------------------------------------------------------------
CUSTOM_SYMBOLS = {
    "DFPlayer_Mini": {
        "desc": "MP3-TF-16P DFPlayer Mini audio module (off board, wired)",
        "pins": [
            ("1", "VCC", "power_in", "L"), ("2", "RX", "input", "L"),
            ("3", "TX", "output", "L"), ("4", "DAC_R", "passive", "L"),
            ("5", "DAC_L", "passive", "L"), ("6", "SPK1", "passive", "R"),
            ("7", "GND", "power_in", "L"), ("8", "SPK2", "passive", "R"),
            ("9", "IO1", "passive", "R"), ("10", "GND2", "passive", "R"),
            ("11", "IO2", "passive", "R"), ("12", "ADKEY1", "passive", "R"),
            ("13", "ADKEY2", "passive", "R"), ("14", "USB+", "passive", "R"),
            ("15", "USB-", "passive", "R"), ("16", "BUSY", "passive", "R"),
        ],
    },
    "NeoPixel_Strip_6px": {
        "desc": "6-pixel WS2812B addressable LED strip, 5 V",
        "pins": [
            ("1", "5V", "power_in", "L"), ("2", "DIN", "input", "L"),
            ("3", "GND", "power_in", "L"), ("4", "DOUT", "output", "R"),
        ],
    },
    "Grove_LCD_16x2": {
        "desc": "Seeed Grove 16x2 LCD Black-on-Yellow V2.0 (JHD1804M1), I2C 0x3E",
        "pins": [
            ("1", "SCL", "input", "L"), ("2", "SDA", "bidirectional", "L"),
            ("3", "VCC", "power_in", "L"), ("4", "GND", "power_in", "L"),
        ],
    },
    "Button_Illuminated_3W": {
        "desc": "Ring-lit Start push button, 3 wires (switch, common, light)",
        "pins": [
            ("1", "SW", "passive", "L"), ("2", "COM", "passive", "L"),
            ("3", "LED+", "passive", "L"),
        ],
    },
    "MDD3A_Driver": {
        "desc": "MAKER MDD3A dual DC motor driver module (channel M1 used)",
        "pins": [
            ("1", "GND", "power_in", "L"), ("2", "M1A", "input", "L"),
            ("3", "M1B", "input", "L"), ("4", "VB+", "power_in", "L"),
            ("5", "VB-", "power_in", "L"), ("6", "M1_OUT_A", "output", "R"),
            ("7", "M1_OUT_B", "output", "R"),
        ],
    },
    "Motor_FIT0458": {
        "desc": "DFRobot FIT0458 6 V geared DC motor (encoder leads unused)",
        "pins": [("1", "M+", "passive", "L"), ("2", "M-", "passive", "L")],
    },
    "Servo_FS5106B": {
        "desc": "FeeTech FS5106B positional servo",
        "pins": [
            ("1", "PWM", "input", "L"), ("2", "V+", "power_in", "L"),
            ("3", "GND", "power_in", "L"),
        ],
    },
    "Barrel_Breakout": {
        "desc": "Female DC barrel jack to 2-screw-terminal breakout, regulated 5 V in",
        "pins": [("1", "5V", "passive", "L"), ("2", "GND", "passive", "L")],
    },
    "SW_Push_2W": {
        "desc": "2-leg momentary push button, off board (the legs are interchangeable)",
        "pins": [("1", "SIG", "passive", "L"), ("2", "GND", "passive", "L")],
    },
    "Wire_Link": {
        "desc": "Insulated wire link soldered between two stripboard holes",
        "pins": [("1", "1", "passive", "L"), ("2", "2", "passive", "R")],
    },
}

# --------------------------------------------------------------------------
# Nets
#   +5V        strips A (and AJ, M), straight from the barrel breakout (no fuse)
#   GND_LOAD   strip C : breakout GND, strips, servo, motor power return
#   GND_LOGIC  strip AI: Uno logic GND, LCD, DFPlayer, buttons, Start, MDD3A GND
# GND_LOAD and GND_LOGIC are separate strips. They join off the board: inside
# the Uno (common GND pins) and inside the MDD3A (signal GND = VB-).
# --------------------------------------------------------------------------

# colour order red, green, blue, yellow
STRIPS = [
    # n, colour,  net,          uno pin, col, DIN row, VDD wire, GND wire,  rgb
    (1, "RED",    "NEO_RED",    "D2",  10, "H", "#FF0000", "#FFFFFF", (1.0, 0.05, 0.05)),
    (2, "GREEN",  "NEO_GREEN",  "D12", 20, "E", "#FFA500", "#808080", (0.05, 1.0, 0.1)),
    (3, "BLUE",   "NEO_BLUE",   "D4",  38, "F", "#FFA500", "#A52A2A", (0.1, 0.3, 1.0)),
    (4, "YELLOW", "NEO_YELLOW", "D3",  48, "G", "#FF0000", "#800080", (1.0, 0.55, 0.0)),
]
STRIP_W, STRIP_L, STRIP_BOTTOM = 10.0, 100.0, -14.0

# Uno wires: (landing row, Uno symbol pin, Uno pin name, net, colour, section)
UNO_WIRES = [
    ("A", "5", "5V", "+5V", "#FF0000", "power"),
    ("C", "7", "GND", "GND_LOAD", "#000000", "power"),
    ("E", "27", "D12", "NEO_GREEN", "#FFFF00", "strips"),
    ("F", "19", "D4", "NEO_BLUE", "#FFFF00", "strips"),
    ("G", "18", "D3", "NEO_YELLOW", "#FFFF00", "strips"),
    ("H", "17", "D2", "NEO_RED", "#FFFF00", "strips"),
    ("J", "26", "D11", "UNO_D11", "#800080", "sound"),
    ("O", "25", "D10", "MP3_TX", "#0000FF", "sound"),
    ("V", "24", "D9", "SERVO_PWM", "#FFFF00", "servo"),
    ("W", "20", "D5", "MOTOR_M1A", "#808080", "motor"),
    ("X", "11", "A2", "MOTOR_M1B", "#00008B", "motor"),
    ("Y", "21", "D6", "BTN1", "#0000FF", "buttons"),
    ("Z", "22", "D7", "BTN2", "#FFA500", "buttons"),
    ("AA", "23", "D8", "BTN3", "#808080", "buttons"),
    ("AB", "9", "A0", "BTN4", "#FFFF00", "buttons"),
    ("AC", "10", "A1", "START_SW", "#FFFF00", "start"),
    ("AD", "12", "A3", "START_LED", "#00FF00", "start"),
    ("AE", "13", "A4", "LCD_SDA", "#FFFFFF", "lcd"),
    ("AF", "14", "A5", "LCD_SCL", "#00FF00", "lcd"),
    ("AI", "6", "GND", "GND_LOGIC", "#000000", "power"),
]
UNO_WIRE_COL = 2


def _part(ref, value, symbol, pins, block, footprint="", on_board=True,
          dnp=False, desc="", holes=None, section="power", model=""):
    """holes: {pin: [(col, row), ...]} for on-board parts."""
    return dict(ref=ref, value=value, symbol=symbol, pins=pins, block=block,
                footprint=footprint, on_board=on_board, dnp=dnp, desc=desc,
                holes=holes or {}, section=section, model=model)


def _land(ref, value, rows_nets, block, section, desc=""):
    """A group of wire landing holes. rows_nets: list of (hole name, net)."""
    n = len(rows_nets)
    pins = {str(i + 1): net for i, (_, net) in enumerate(rows_nets)}
    holes = {str(i + 1): [hole(h)] for i, (h, _) in enumerate(rows_nets)}
    sym = "Connector_Generic:Conn_01x%02d" % n
    return _part(ref, value, sym, pins, block, "alien:Wires_" + ref,
                 desc=desc or "Wire ends soldered into the stripboard",
                 holes=holes, section=section)


_UNO = {str(i): None for i in range(1, 33)}
_UNO.update({pin: net for _, pin, _, net, _, _ in UNO_WIRES})

_DFP = {str(i): None for i in range(1, 17)}
_DFP.update({"1": "+5V", "2": "MP3_RX", "3": "MP3_TX", "6": "SPK1",
             "7": "GND_LOGIC", "8": "SPK2"})
# Pin rows 17.78 mm (7 holes) apart: DFRobot DFR0299 dimension drawing
# (module 20.32 x 20.32 mm, 2.54 mm pin pitch). Only used to draw the module.
DF_ROW_SPACING = 7 * PITCH

# Play buttons, left to right = Button 1 to 4: (signal hole, ground hole)
BUTTON_HOLES = [("Y11", "AI12"), ("Z21", "AI22"), ("AA31", "AI32"), ("AB41", "AI42")]

PARTS = [
    _part("A1", "Arduino Uno R3", "MCU_Module:Arduino_UNO_R3", _UNO, "uno",
          on_board=False, desc="Sits beside the board; 20 jumper wires to holes"),
    _land("J1", "UNO WIRES", [("%s%d" % (r, UNO_WIRE_COL), net)
                              for r, _, _, net, _, _ in UNO_WIRES], "uno", "power"),

    _land("J7", "DFPLAYER WIRES", [("M28", "+5V"), ("N28", "MP3_RX"),
                                   ("O28", "MP3_TX"), ("S28", "GND_LOGIC")],
          "audio", "sound"),
    _part("U1", "DFPlayer Mini (MP3-TF-16P)", "alien:DFPlayer_Mini", _DFP, "audio",
          on_board=False, section="sound",
          desc="Beside the board: +5V, GND, RX, TX to the board; speaker on SPK1/SPK2"),
    _part("R1", "1k", "Device:R", {"1": "UNO_D11", "2": "MP3_RX"}, "audio",
          "alien:R_1k", holes={"1": [hole("J22")], "2": [hole("N22")]},
          section="sound", model="resistor.wrl",
          desc="Series resistor Uno D11 -> DFPlayer RX"),
    _part("LS1", "8ohm 0.5W speaker", "Device:Speaker",
          {"1": "SPK1", "2": "SPK2"}, "audio", on_board=False),

    _land("J10", "5V POWER IN", [("A58", "+5V"), ("C58", "GND_LOAD")], "power", "power"),
    _part("PS1", "Barrel jack breakout 5V", "alien:Barrel_Breakout",
          {"1": "+5V", "2": "GND_LOAD"}, "power", on_board=False),

    _land("J11", "START WIRES", [("AC50", "START_SW"), ("AI50", "GND_LOGIC"),
                                 ("AD50", "START_LED")], "controls", "start"),
    _part("SW5", "Ring-lit START", "alien:Button_Illuminated_3W",
          {"1": "START_SW", "2": "GND_LOGIC", "3": "START_LED"}, "controls",
          on_board=False),

    _land("J6", "LCD WIRES", [("AF9", "LCD_SCL"), ("AE8", "LCD_SDA"),
                              ("AJ8", "+5V"), ("AI9", "GND_LOGIC")], "display", "lcd"),
    _part("DS1", "Grove 16x2 LCD", "alien:Grove_LCD_16x2",
          {"1": "LCD_SCL", "2": "LCD_SDA", "3": "+5V", "4": "GND_LOGIC"}, "display",
          on_board=False),

    _land("J8", "SERVO WIRES", [("V54", "SERVO_PWM"), ("A54", "+5V"),
                                ("C54", "GND_LOAD")], "motion", "servo"),
    _part("M1", "FS5106B servo", "alien:Servo_FS5106B",
          {"1": "SERVO_PWM", "2": "+5V", "3": "GND_LOAD"}, "motion", on_board=False),
    _land("J9", "MDD3A WIRES", [("AI56", "GND_LOGIC"), ("W56", "MOTOR_M1A"),
                                ("X56", "MOTOR_M1B"), ("A56", "+5V"),
                                ("C56", "GND_LOAD")], "motion", "motor"),
    _part("U2", "MAKER MDD3A", "alien:MDD3A_Driver",
          {"1": "GND_LOGIC", "2": "MOTOR_M1A", "3": "MOTOR_M1B", "4": "+5V",
           "5": "GND_LOAD", "6": "MOTOR_OUT_A", "7": "MOTOR_OUT_B"}, "motion",
          on_board=False),
    _part("M2", "FIT0458 motor", "alien:Motor_FIT0458",
          {"1": "MOTOR_OUT_A", "2": "MOTOR_OUT_B"}, "motion", on_board=False),
]

for _n, (_sig, _gnd) in enumerate(BUTTON_HOLES, start=1):
    PARTS.append(_land(
        "J%d" % (_n + 11), "BUTTON %d WIRES" % _n,
        [(_sig, "BTN%d" % _n), (_gnd, "GND_LOGIC")], "controls", "buttons"))
    PARTS.append(_part(
        "SW%d" % _n, "BUTTON %d" % _n, "alien:SW_Push_2W",
        {"1": "BTN%d" % _n, "2": "GND_LOGIC"}, "controls", on_board=False,
        section="buttons",
        desc="Off-board 2-leg momentary push button (INPUT_PULLUP: no resistor)"))

for _n, _col, _net, _pin, _c, _r, _vw, _gw, _rgb in STRIPS:
    PARTS.append(_land(
        "J%d" % (_n + 1), "%s STRIP WIRES" % _col,
        [("A%d" % (_c - 1), "+5V"), ("%s%d" % (_r, _c), _net),
         ("C%d" % (_c + 1), "GND_LOAD")], "leds", "strips"))
    PARTS.append(_part(
        "STR%d" % _n, "%s 6px WS2812B (%s)" % (_col, _pin),
        "alien:NeoPixel_Strip_6px",
        {"1": "+5V", "2": _net, "3": "GND_LOAD", "4": None},
        "leds", on_board=False))

# --------------------------------------------------------------------------
# Wire links on the component side (vertical, insulated)
# (ref, hole a, hole b, net, colour, section)
# --------------------------------------------------------------------------
LINKS = [
    ("W1", "A24", "M24", "+5V", "#FF0000", "sound"),
    ("W2", "A59", "AJ59", "+5V", "#FF0000", "lcd"),
    ("W3", "S26", "AI26", "GND_LOGIC", "#000000", "sound"),
]
for _ref, _a, _b, _net, _colr, _sec in LINKS:
    PARTS.append(_part(
        _ref, "Link", "alien:Wire_Link", {"1": _net, "2": _net},  # StripForge's value
        "links", "alien:Link_" + _ref, holes={"1": [hole(_a)], "2": [hole(_b)]},
        section=_sec, desc="Insulated wire link %s to %s" % (_a, _b)))

# --------------------------------------------------------------------------
# Track cuts: (hole name, section). The copper strip is removed AT that hole.
# --------------------------------------------------------------------------
# This build needs none: nothing with two different nets shares a strip.
CUTS = []

# Heavy tinned bus wire soldered ALONG a strip on the copper side (motor and
# LED current is too much for bare strip copper): (hole a, hole b, net)
BUS_WIRES = [("A2", "A59", "+5V"), ("C2", "C58", "GND_LOAD")]

# --------------------------------------------------------------------------
# Off-board modules (3D board-only footprints). `at` = world position of the
# footprint origin; models are authored in module-local coordinates BEFORE
# rotation (x right, y down, z up; z = 0 is the protoboard top surface, the
# table is at z = -BOARD_THICKNESS). anchors: pin -> (x, y, z, ex, ey, kind):
# where a wire attaches, module-local, and the unit direction it leaves in.
# kind "header" = enters from the top, "terminal"/"pad" = from the side (ex,ey).
# --------------------------------------------------------------------------
UNO_OUTLINE = (-28.0, -50.8, 40.64, 2.54)      # x1, y1, x2, y2 rel. pin 1
UNO_USB = (-34.29, -41.27, -18.41, -29.84)     # USB-B, top-left
UNO_JACK = (-29.84, -9.53, -16.51, -0.64)      # DC jack, bottom-left
UNO_HOLES = [(-12.7, -48.26), (-13.97, 0.0), (38.1, -33.02), (38.1, -5.08)]
UNO_HEADER_Z = 8.5                             # top of the female headers


DFPLAYER_BODY = (-1.27, -1.27, 19.05, 19.05)   # 20.32 x 20.32, rel. pin 1


def dfplayer_pads():
    """{pin: (x, y)} relative to pin 1. Rows 17.78 mm apart, 2.54 mm pitch."""
    pads = {str(i + 1): (0.0, i * PITCH) for i in range(8)}
    pads.update({str(9 + i): (DF_ROW_SPACING, (7 - i) * PITCH) for i in range(8)})
    return pads


def uno_pads():
    """{symbol pin: (x, y)} relative to pin 1, TOP view of the Uno (USB left,
    digital pins along the top edge). Verified against KiCad's official
    template/Arduino_Uno board. (The stock Module:Arduino_UNO_R3 footprint is
    mirrored relative to this view; do not use it.)"""
    xs = [0, 2.54, 5.08, 7.62, 10.16, 12.7, 15.24, 17.78,
          22.86, 25.4, 27.94, 30.48, 33.02, 35.56]
    pads = {str(i + 1): (x, 0.0) for i, x in enumerate(xs)}
    dx = [35.56, 33.02, 30.48, 27.94, 25.4, 22.86, 20.32, 17.78,
          13.72, 11.18, 8.64, 6.1, 3.56, 1.02, -1.52, -4.06, -6.6, -9.14]
    pads.update({str(15 + i): (x, -48.26) for i, x in enumerate(dx)})
    return pads


def _mod(ref, model, at, size, label, anchors, rot=0):
    return dict(ref=ref, model=model, at=at, rot=rot, size=size, label=label,
                anchors=anchors)


def _dfplayer_anchors():
    """Anchors of the wired pins, module-local with the body centred."""
    cx = (DFPLAYER_BODY[0] + DFPLAYER_BODY[2]) / 2
    cy = (DFPLAYER_BODY[1] + DFPLAYER_BODY[3]) / 2
    pads = dfplayer_pads()
    return {pin: (round(pads[pin][0] - cx, 3), round(pads[pin][1] - cy, 3),
                  3.0, -1, 0, "pad")
            for pin, net in _DFP.items() if net}


# The Uno is turned 90 deg clockwise (rot 270): USB points up, digital header
# faces the protoboard.
MODULES = [
    _mod("A1", "uno_r3.wrl", (-72.8, 44.0), (68.64, 53.34), "ARDUINO UNO R3",
         {pin: (uno_pads()[pin][0], uno_pads()[pin][1], UNO_HEADER_Z, 0, 0, "header")
          for _, pin, _, _, _, _ in UNO_WIRES}, rot=270),
    _mod("DS1", "lcd.wrl", (-26.0, 134.0), (80.0, 36.0), "GROVE LCD",
         {str(i + 1): (-32.0 + 3.0 * i, -15.0, 8.0, 0, -1, "header") for i in range(4)}),
    _mod("U1", "dfplayer.wrl", (82.5, -30.0), (20.32, 20.32), "DFPLAYER",
         _dfplayer_anchors()),
    _mod("LS1", "speaker.wrl", (82.0, -72.0), (28.0, 28.0), "SPEAKER",
         {"1": (-4.0, -12.0, 3.0, 0, -1, "pad"), "2": (4.0, -12.0, 3.0, 0, -1, "pad")},
         rot=90),
    _mod("SW5", "start_button.wrl", (140.0, 132.0), (24.0, 24.0), "START",
         {"1": (-6.0, -10.0, 5.0, 0, -1, "terminal"), "2": (0.0, -10.0, 5.0, 0, -1, "terminal"),
          "3": (6.0, -10.0, 5.0, 0, -1, "terminal")}),
    _mod("PS1", "barrel.wrl", (195.0, 6.0), (30.0, 16.0), "5V BARREL",
         {"1": (-12.0, -4.0, 6.0, -1, 0, "terminal"), "2": (-12.0, 4.0, 6.0, -1, 0, "terminal")}),
    _mod("U2", "mdd3a.wrl", (206.0, 46.0), (50.0, 28.0), "MDD3A",
         {"1": (-21.0, -9.0, 6.0, -1, 0, "terminal"), "2": (-21.0, -4.5, 6.0, -1, 0, "terminal"),
          "3": (-21.0, 0.0, 6.0, -1, 0, "terminal"), "4": (-21.0, 4.5, 6.0, -1, 0, "terminal"),
          "5": (-21.0, 9.0, 6.0, -1, 0, "terminal"),
          "6": (-2.5, 12.0, 6.4, 0, 1, "terminal"), "7": (2.5, 12.0, 6.4, 0, 1, "terminal")}),
    _mod("M2", "motor.wrl", (206.0, 82.0), (46.0, 20.0), "FIT0458 MOTOR",
         {"1": (-2.5, -9.0, 6.0, 0, -1, "pad"), "2": (2.5, -9.0, 6.0, 0, -1, "pad")}),
    _mod("M1", "servo.wrl", (206.0, 114.0), (40.0, 20.0), "FS5106B SERVO",
         {"1": (-18.0, -3.0, 5.0, -1, 0, "pad"), "2": (-18.0, 0.0, 5.0, -1, 0, "pad"),
          "3": (-18.0, 3.0, 5.0, -1, 0, "pad")}),
]
BUTTON_X = [32.0, 57.0, 82.0, 107.0]
for _n, _x in enumerate(BUTTON_X, start=1):
    MODULES.append(_mod(
        "SW%d" % _n, "push_button.wrl", (_x, 128.0), (14.0, 22.0), "BUTTON %d" % _n,
        {"1": (-3.5, -10.0, 3.0, 0, -1, "pad"), "2": (3.5, -10.0, 3.0, 0, -1, "pad")}))

for _n, _col, _net, _pin, _c, _r, _vw, _gw, _rgb in STRIPS:
    MODULES.append(_mod(
        "STR%d" % _n, "strip_%s.wrl" % _col.lower(),
        (hole_xy((_c, 0))[0], STRIP_BOTTOM - STRIP_L / 2), (STRIP_W, STRIP_L),
        "%s STRIP (%s)" % (_col, _pin),
        {str(i + 1): (-2.54 + 2.54 * i, STRIP_L / 2 - 1.5, 0.0, 0, 1, "pad")
         for i in range(3)}))

# --------------------------------------------------------------------------
# Module -> board wires: (module ref, module pin, J ref, J pin, colour, section)
# --------------------------------------------------------------------------
WIRES = [("A1", pin, "J1", str(i + 1), colr, sec)
         for i, (_, pin, _, _, colr, sec) in enumerate(UNO_WIRES)]


def _w(mod, jref, section, colours, mpins=None):
    for i, colr in enumerate(colours):
        WIRES.append((mod, mpins[i] if mpins else str(i + 1), jref, str(i + 1),
                      colr, section))


for _n, _col, _net, _pin, _c, _r, _vw, _gw, _rgb in STRIPS:
    _w("STR%d" % _n, "J%d" % (_n + 1), "strips", [_vw, "#FFFF00", _gw])
_w("U1", "J7", "sound", ["#FF0000", "#800080", "#0000FF", "#000000"],
   mpins=["1", "2", "3", "7"])
_w("PS1", "J10", "power", ["#FF0000", "#C4A484"])
for _n, _colr in enumerate(["#0000FF", "#FFA500", "#808080", "#FFFF00"], start=1):
    _w("SW%d" % _n, "J%d" % (_n + 11), "buttons", [_colr, "#000000"])
_w("DS1", "J6", "lcd", ["#FFFF00", "#FFFFFF", "#FFA500", "#000000"])
_w("SW5", "J11", "start", ["#0000FF", "#000000", "#00FF00"])
_w("M1", "J8", "servo", ["#FFFF00", "#FFA500", "#000000"])
_w("U2", "J9", "motor", ["#000000", "#808080", "#00008B", "#FFA500", "#000000"])

# Module -> module wires that never touch the board
# (ref a, pin a, ref b, pin b, colour, section)
DIRECT_WIRES = [("U1", "6", "LS1", "1", "#808080", "sound"),
                ("U1", "8", "LS1", "2", "#808080", "sound"),
                ("U2", "6", "M2", "1", "#FF0000", "motor"),
                ("U2", "7", "M2", "2", "#000000", "motor")]

COLOUR_NAMES = {"#FF0000": "red", "#000000": "black", "#FFFF00": "yellow",
                "#800080": "purple", "#0000FF": "blue", "#808080": "grey",
                "#00008B": "dark blue", "#FFA500": "orange", "#00FF00": "green",
                "#FFFFFF": "white", "#C4A484": "light brown", "#A52A2A": "brown"}

# Build order / per-circuit views: (key, title, one-line description)
SECTIONS = [
    ("power", "Power", "5 V input, bus wires, Uno 5V and GND wires"),
    ("sound", "Sound", "1k resistor, two links, DFPlayer wires, speaker on the DFPlayer"),
    ("buttons", "Play buttons", "Two wires to each off-board button, Uno D6 D7 D8 A0"),
    ("start", "Start button", "Ring-lit Start button, Uno A1 and A3"),
    ("lcd", "LCD", "Grove LCD, +5 V lower strip link, Uno A4 A5"),
    ("strips", "LED strips", "Four 6-pixel strips, Uno D2 D12 D4 D3"),
    ("servo", "Servo", "FS5106B servo, Uno D9"),
    ("motor", "Motor", "MDD3A driver and FIT0458 motor, Uno D5 A2"),
]

# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def parts_by_ref():
    return {p["ref"]: p for p in PARTS}


def modules_by_ref():
    return {m["ref"]: m for m in MODULES}


def rotate(x, y, deg):
    """KiCad footprint rotation (counter-clockwise on a y-down screen)."""
    q = int(round(deg / 90.0)) % 4
    return [(x, y), (y, -x), (-x, -y), (-y, x)][q]


def anchor_world(ref, pin):
    """((x, y, z), (ex, ey), kind) of a module wire anchor in world coords."""
    m = modules_by_ref()[ref]
    x, y, z, ex, ey, kind = m["anchors"][pin]
    rx, ry = rotate(x, y, m["rot"])
    dx, dy = rotate(ex, ey, m["rot"])
    return ((round(m["at"][0] + rx, 3), round(m["at"][1] + ry, 3), z), (dx, dy), kind)


def pin_name(ref, pin):
    """Human pin name of any part pin (for tables and labels)."""
    p = parts_by_ref()[ref]
    if ref == "A1":
        return next(n for _, q, n, _, _, _ in UNO_WIRES if q == pin)
    if p["symbol"].startswith("alien:"):
        return next(x[1] for x in CUSTOM_SYMBOLS[p["symbol"][6:]]["pins"] if x[0] == pin)
    if ref == "LS1":
        return "SPK%s" % pin
    return pin


def wire_list():
    """Every module-to-board wire with its landing hole, in section order."""
    parts = parts_by_ref()
    order = [s[0] for s in SECTIONS]
    out = []
    for mref, mpin, jref, jpin, colr, sec in WIRES:
        h = parts[jref]["holes"][jpin][0]
        out.append(dict(module=mref, pin=mpin, pin_name=pin_name(mref, mpin),
                        j=jref, jpin=jpin, hole=h, hole_name=hole_name(h),
                        net=parts[jref]["pins"][jpin], colour=colr,
                        colour_name=COLOUR_NAMES[colr], section=sec))
    return sorted(out, key=lambda w: (order.index(w["section"]), w["hole"][1], w["hole"][0]))


def segments():
    """Copper strip pieces after the cuts: list of (row, first col, last col)."""
    cut = {hole(h) for h, _ in CUTS}
    out = []
    for r in range(ROWS):
        start = None
        for c in range(1, COLS + 2):
            blocked = c > COLS or (c, r) in cut
            if not blocked and start is None:
                start = c
            if blocked and start is not None:
                out.append((r, start, c - 1))
                start = None
    return out


def segment_of(h):
    for i, (r, a, b) in enumerate(segments()):
        if r == h[1] and a <= h[0] <= b:
            return i
    return None


def used_holes():
    """{(col, row): (ref, pin, net or None)}"""
    out = {}
    for p in PARTS:
        for pin, hs in p["holes"].items():
            for h in hs:
                assert h not in out, "hole %s used twice: %s and %s" % (
                    hole_name(h), out.get(h), (p["ref"], pin))
                out[h] = (p["ref"], pin, p["pins"][pin])
    return out


def board_groups():
    """Electrical groups on the bare board: strips minus cuts, joined by links.
    Returns {group id: set of segment indexes}, and segment -> group id."""
    segs = segments()
    parent = list(range(len(segs)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for _, a, b, _, _, _ in LINKS:
        parent[find(segment_of(hole(a)))] = find(segment_of(hole(b)))
    groups = {}
    for i in range(len(segs)):
        groups.setdefault(find(i), set()).add(i)
    return groups, {i: find(i) for i in range(len(segs))}


def segment_nets():
    """{segment index: net} for every segment that is electrically in use."""
    used = used_holes()
    groups, seg_group = board_groups()
    gnet = {}
    for h, (ref, pin, net) in used.items():
        i = segment_of(h)
        assert i is not None, "lead in a cut hole: " + hole_name(h)
        if net:
            g = seg_group[i]
            assert gnet.setdefault(g, net) == net, "SHORT at %s: %s joins %s" % (
                hole_name(h), net, gnet[g])
    return {i: gnet[seg_group[i]] for i in seg_group if seg_group[i] in gnet}


def nets(on_board_only=False):
    """{net: [(ref, pin), ...]}"""
    out = {}
    for p in PARTS:
        if on_board_only and not p["on_board"]:
            continue
        for pin, net in p["pins"].items():
            if net:
                out.setdefault(net, []).append((p["ref"], pin))
    return {k: sorted(v) for k, v in sorted(out.items())}


OFF_BOARD_ONLY_NETS = ["MOTOR_OUT_A", "MOTOR_OUT_B", "SPK1", "SPK2"]  # never on the PCB


def _selfcheck():
    refs = [p["ref"] for p in PARTS]
    assert len(refs) == len(set(refs)), "duplicate refs"
    parts = parts_by_ref()
    for name, nodes in nets().items():
        assert len(nodes) >= 2, "single-node net " + name
    for p in PARTS:
        if p["symbol"].startswith("alien:"):
            want = {x[0] for x in CUSTOM_SYMBOLS[p["symbol"][6:]]["pins"]}
            assert want == set(p["pins"]), "pin mismatch " + p["ref"]
        assert bool(p["holes"]) == p["on_board"], p["ref"]
        if p["on_board"]:
            assert set(p["holes"]) == set(p["pins"]), p["ref"]
            for hs in p["holes"].values():
                for c, r in hs:
                    assert 1 <= c <= COLS and 0 <= r < ROWS, p["ref"]
    used = used_holes()
    segment_nets()  # raises on a short
    # every on-board net is ONE connected copper group
    _, seg_group = board_groups()
    net_groups = {}
    for h, (_, _, net) in used.items():
        if net:
            net_groups.setdefault(net, set()).add(seg_group[segment_of(h)])
    for net, g in net_groups.items():
        assert len(g) == 1, "OPEN: net %s is split into %d pieces" % (net, len(g))
    # links: vertical, never cross each other or pass over a used hole
    spans = {}
    for ref, a, b, _, _, _ in LINKS:
        (ca, ra), (cb, rb) = hole(a), hole(b)
        assert ca == cb and ra < rb, ref
        for r in range(ra + 1, rb):
            assert (ca, r) not in used, "%s runs over %s" % (ref, hole_name((ca, r)))
            assert spans.setdefault((ca, r), ref) == ref, "links overlap: " + ref
    # wiring only: landing groups, links and the one series resistor
    soldered = {p["ref"] for p in PARTS
                if p["on_board"] and not p["ref"].startswith(("J", "W"))}
    assert soldered == {"R1"}, "only R1 may be soldered on the board: %s" % soldered
    for net in OFF_BOARD_ONLY_NETS:
        assert all(not parts[r]["on_board"] for r, _ in nets()[net]), net
    # every module/board pin is wired exactly once and nets agree
    seen = set()
    for mref, mpin, jref, jpin, _, _ in WIRES:
        assert parts[mref]["pins"][mpin] == parts[jref]["pins"][jpin], (
            "wire joins two nets: %s.%s %s.%s" % (mref, mpin, jref, jpin))
        assert (jref, jpin) not in seen and (mref, mpin) not in seen, (jref, jpin)
        seen.update([(jref, jpin), (mref, mpin)])
        assert mpin in modules_by_ref()[mref]["anchors"], (mref, mpin)
    for a, pa, b, pb, _, _ in DIRECT_WIRES:
        assert parts[a]["pins"][pa] == parts[b]["pins"][pb]
        seen.update([(a, pa), (b, pb)])
    for p in PARTS:
        for pin, net in p["pins"].items():
            if net and (p["ref"].startswith("J") or not p["on_board"]):
                assert (p["ref"], pin) in seen, "no wire for %s.%s" % (p["ref"], pin)


_selfcheck()

if __name__ == "__main__":
    for net, nodes in nets().items():
        print("%-11s %s" % (net, " ".join("%s.%s" % t for t in nodes)))
    print()
    for w in wire_list():
        print("%-8s %-5s %-8s -> %-5s %-10s %s" % (
            w["section"], w["module"], w["pin_name"], w["hole_name"], w["net"],
            w["colour_name"]))
    print()
    print(len(PARTS), "parts,", len(nets()), "nets,", len(WIRES), "wires,",
          len(LINKS), "links,", len(CUTS), "cuts,", len(used_holes()), "used holes")
    print("self-check PASS: no shorts, no opens on the stripboard")
