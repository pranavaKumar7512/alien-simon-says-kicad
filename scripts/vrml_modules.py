"""Models of the off-board modules that stand on the table around the board.

Each builder takes (mesh, d, module) and draws module-local, unrotated:
z = 0 is the stripboard top surface and the table is at TABLE (-1.6). Every
connector is built from module["anchors"], so it sits where the wires attach.

TAG_START[model] is how far inward from an anchor the overlay may print that
pin's name; the surface there is kept clear.
"""

from vrml_core import (Mat, metal, BLACK, PLASTIC, CHIP, WHITE, SILK, SILVER,
                       STEEL, GOLD, DARK, TABLE)
from vrml_text import text

BLUE_TB = Mat("#1d63c9", 0.3, 0.4)
TAN = Mat("#b08d5a")

TAG_START = {"uno_r3.wrl": 1.8, "lcd.wrl": 3.4, "speaker.wrl": 2.0,
             "start_button.wrl": 2.4, "barrel.wrl": 7.4,
             "mdd3a.wrl": 4.8, "motor.wrl": 2.0, "servo.wrl": 3.6,
             "dfplayer.wrl": 1.6, "push_button.wrl": 2.0, "strip": 2.0}


def groups(module):
    """{(ex, ey): [(pin, x, y, z), ...]} anchors sharing an exit direction."""
    out = {}
    for pin, (x, y, z, ex, ey, _) in sorted(module["anchors"].items()):
        out.setdefault((ex, ey), []).append((pin, x, y, z))
    return out


def edge_box(mesh, mat, pins, e, margin, inward, outward, z1, z2):
    """Box around a group of anchors, reaching `inward` into the module and
    `outward` along their exit direction."""
    xs, ys = [p[1] for p in pins], [p[2] for p in pins]
    x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
    if e[0]:
        y1, y2 = y1 - margin, y2 + margin
        a, b = x1 - e[0] * inward, x2 + e[0] * outward
        x1, x2 = min(a, b), max(a, b)
    else:
        x1, x2 = x1 - margin, x2 + margin
        a, b = y1 - e[1] * inward, y2 + e[1] * outward
        y1, y2 = min(a, b), max(a, b)
    mesh.box(mat, x1, y1, x2, y2, z1, z2)
    return x1, y1, x2, y2


def screw_terminal(mesh, pins, e, z1, top, inward=4.4, outward=0.0):
    """Blue screw-terminal block; the wires leave its face towards e."""
    edge_box(mesh, BLUE_TB, pins, e, 2.2, inward, outward, z1, top)
    for _, x, y, z in pins:
        sx, sy = x - e[0] * 2.2, y - e[1] * 2.2
        mesh.cyl(SILVER, sx, sy, 1.5, top, top + 0.35, n=16)
        mesh.cbox(DARK, sx, sy, 2.4 if e[1] else 0.5, 0.5 if e[1] else 2.4,
                  top + 0.35, top + 0.4)
        fx, fy = x + e[0] * outward, y + e[1] * outward
        if e[1]:
            mesh.box(DARK, fx - 1.4, fy, fx + 1.4, fy + e[1] * 0.06, z - 1.3, z + 1.3)
        else:
            mesh.box(DARK, fx, fy - 1.4, fx + e[0] * 0.06, fy + 1.4, z - 1.3, z + 1.3)


def solder_pads(mesh, pins, base):
    """Gold pad with a solder bead rising to each anchor."""
    for _, x, y, z in pins:
        mesh.cbox(GOLD, x, y, 1.9, 1.9, base, base + 0.12)
        mesh.rod(SILVER, (x, y, base + 0.1), (x, y, z), 0.8, n=14, r1=0.45)


# --------------------------------------------------------------------------
def lcd(mesh, d, mod):
    w, h = mod["size"][0] / 2, mod["size"][1] / 2
    pcb_lo, pcb_hi = 3.4, 5.0
    mesh.rbox(Mat("#1c3f8f", 0.25, 0.35), -w, -h, w, h, pcb_lo, pcb_hi, 2.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * (w - 3.0), sy * (h - 3.0)
            mesh.cyl(WHITE, px, py, 2.2, TABLE, pcb_lo)
            mesh.cyl(SILVER, px, py, 1.8, pcb_hi, pcb_hi + 0.8, n=16)
            mesh.cbox(DARK, px, py, 2.2, 0.5, pcb_hi + 0.8, pcb_hi + 0.84)
    # white Grove socket; the four wires plug into its top face
    for e, pins in groups(mod).items():
        z = pins[0][3]
        edge_box(mesh, WHITE, pins, e, 2.0, 1.4, 2.4, pcb_hi, z)
        for _, x, y, _z in pins:
            mesh.cbox(GOLD, x, y, 1.1, 1.1, z, z + 0.05)
    # bezel and screen, below the strip kept free for the pin names
    bx1, bx2, by1, by2 = -34.0, 34.0, -4.0, 16.0
    frame = Mat("#0c0c0d", 0.35, 0.5)
    face, glass = pcb_hi + 6.0, pcb_hi + 5.2
    wx1, wx2, wy1, wy2 = -31.5, 31.5, -1.6, 13.8
    mesh.box(frame, bx1, by1, bx2, wy1, pcb_hi, face)
    mesh.box(frame, bx1, wy2, bx2, by2, pcb_hi, face)
    mesh.box(frame, bx1, wy1, wx1, wy2, pcb_hi, face)
    mesh.box(frame, wx2, wy1, bx2, wy2, pcb_hi, face)
    mesh.box(Mat("#a9c92a", 0.1, 0.3, glow=0.35), wx1, wy1, wx2, wy2, pcb_hi, glass)
    cell, ink = Mat("#9cbd24", 0.1, 0.3, glow=0.3), Mat("#142208", 0.0, 0.1)
    px, py = 0.63, 0.80
    mid = (wy1 + wy2) / 2
    for r, line in enumerate(("SCORE:0000000007", "BEST:0000000012 ")):
        cy = mid + (r - 0.5) * 7.0
        left = -((len(line) * 6 - 1) * px) / 2
        for i in range(len(line)):
            x = left + i * 6 * px
            mesh.quad(cell, x - 0.12, cy - 3.5 * py - 0.15, x + 5 * px + 0.12,
                      cy + 3.5 * py + 0.15, glass + 0.03)
        text(mesh, ink, line, 0.0, cy, glass + 0.07, px, py=py, fill=0.88)


def speaker(mesh, d, mod):
    t = TABLE
    r = mod["size"][0] / 2
    mesh.cyl(STEEL, 0, 0, 9.5, t, t + 2.0, n=48)
    mesh.revolve(Mat("#3a3c40", 0.5, 0.5), 0, 0,
                 [(9.5, t + 2.0), (r, t + 3.4), (r, 2.2), (r - 1.3, 2.2)])
    mesh.annulus(SILVER, 0, 0, r - 1.3, r - 0.4, 1.9, 2.4)
    mesh.revolve(Mat("#0e0e10", 0.1, 0.2), 0, 0,
                 [(r - 1.3, 2.1), (r - 2.2, 2.6), (r - 3.2, 1.8)])
    mesh.revolve(Mat("#4a4743", 0.12, 0.25), 0, 0,
                 [(r - 3.2, 1.8), (8.0, 0.9), (4.8, 0.2)])
    mesh.revolve(Mat("#1c1c20", 0.2, 0.3), 0, 0,
                 [(4.8, 0.2), (3.9, 1.2), (2.2, 1.8), (0.0, 2.0)])
    for e, pins in groups(mod).items():
        edge_box(mesh, Mat("#8a6b2f"), pins, e, 2.2, 1.5, 1.1, 2.0, 2.5)
        solder_pads(mesh, pins, 2.5)


def start_button(mesh, d, mod):
    t = TABLE
    r = mod["size"][0] / 2
    body = Mat("#161618", 0.3, 0.45)
    mesh.revolve(body, 0, 0, [(0.0, t), (r - 0.6, t), (r - 0.6, 3.0), (r, 3.4),
                              (r, 4.2), (r - 0.8, 4.6), (0.0, 4.6)])
    for e, pins in groups(mod).items():
        z = pins[0][3]
        edge_box(mesh, BLACK, pins, e, 1.8, 1.4, 1.6, 3.0, z - 0.4)
        for _, x, y, _z in pins:
            mesh.cbox(GOLD, x, y, 1.8, 1.8, z - 0.4, z)
    mesh.revolve(metal("#d5d8da"), 0, 0, [(8.8, 4.6), (8.4, 5.4), (7.8, 5.6)])
    glow = Mat("#2cff4a", 0.4, 0.5, glow=0.95)
    mesh.revolve(glow, 0, 0, [(7.8, 5.6), (7.5, 6.6), (6.9, 6.9), (6.4, 6.3), (6.3, 4.6)])
    cap = Mat("#0f6b25", 0.5, 0.6, glow=0.15)
    mesh.revolve(cap, 0, 0, [(6.1, 4.6), (6.1, 8.2), (5.7, 8.9), (0.0, 8.9)])
    text(mesh, Mat("#ffffff", glow=0.6), "START", 0.0, 2.6, 8.95, 0.34, py=0.46)


def barrel(mesh, d, mod):
    w, h = mod["size"][0] / 2, mod["size"][1] / 2
    mesh.rbox(Mat("#10603a", 0.25, 0.35), -w, -h, w, h, TABLE, 0.0, 1.0)
    ex = 0
    for e, pins in groups(mod).items():
        screw_terminal(mesh, pins, e, 0.0, 8.4)
        ex = e[0]
    s = -ex or 1                       # the jack faces away from the terminals

    def bx(mat, a, b, y1, y2, z1, z2):
        mesh.box(mat, s * a, y1, s * b, y2, z1, z2)

    zc = 6.6
    bx(PLASTIC, 3.0, 11.4, -4.6, 4.6, 0.0, 11.0)
    bx(PLASTIC, 11.4, w, -4.6, 4.6, 0.0, 1.8)
    mesh.rod(PLASTIC, (s * 11.4, 0, zc), (s * (w - 0.1), 0, zc), 4.4, n=32)
    mesh.rod(DARK, (s * (w - 0.1), 0, zc), (s * (w - 0.04), 0, zc), 3.2, n=32)
    mesh.rod(GOLD, (s * (w - 0.1), 0, zc), (s * w, 0, zc), 1.0, n=16)
    mesh.annulus(SILVER, s * 7.2, 0, 1.0, 2.0, 11.0, 11.05, n=24)


def dfplayer(mesh, d, mod):
    """MP3-TF-16P module lying beside the board; pins 1-8 are the left row."""
    pads = d.dfplayer_pads()
    x1, y1, x2, y2 = d.DFPLAYER_BODY
    ox, oy = (x1 + x2) / 2, (y1 + y2) / 2
    w, h = mod["size"][0] / 2, mod["size"][1] / 2
    lo, top = 0.4, 1.6
    mesh.box(Mat("#1546a8", 0.3, 0.4), -w, -h, w, h, lo, top)
    for sx in (-w + 2.0, w - 2.0):
        for sy in (-h + 0.9, h - 0.9):
            mesh.cyl(WHITE, sx, sy, 0.8, TABLE, lo, n=12)
    wired = set(mod["anchors"])
    for pin, (px, py) in pads.items():
        x, y = px - ox, py - oy
        mesh.cyl(GOLD, x, y, 0.95, top, top + 0.12, n=14)
        if pin not in wired:
            mesh.disc(DARK, x, y, 0.45, top + 0.15, n=10)
    for e, pins in groups(mod).items():
        for _, x, y, z in pins:
            mesh.rod(SILVER, (x, y, top + 0.1), (x, y, z), 0.7, n=12, r1=0.45)
    # card socket and chips, on the half away from the wired pins and tags
    sx1, sx2, sy1, sy2 = -1.4, 6.6, -3.6, h - 0.8
    mesh.box(metal("#a4a8ad"), sx1, sy1, sx2, sy2, top, top + 1.9)
    mesh.box(DARK, sx1 + 0.8, sy2 - 0.05, sx2 - 0.8, sy2 + 0.35, top + 0.3, top + 1.2)
    text(mesh, DARK, "TF CARD", (sx1 + sx2) / 2, 2.0, top + 1.95, 0.2, rot=90)
    mesh.box(CHIP, -0.4, -8.8, 5.6, -5.4, top, top + 1.3)
    mesh.disc(DARK, 0.4, -8.0, 0.4, top + 1.33)
    for i in range(5):
        for yy in (-9.2, -5.0):
            mesh.cbox(SILVER, 0.6 + i, yy, 0.4, 0.7, top, top + 0.3)


def push_button(mesh, d, mod):
    """Round momentary push button with two legs, off the board."""
    w = mod["size"][0] / 2
    cy, r = 4.4, w - 0.6
    body = Mat("#161618", 0.3, 0.45)
    mesh.revolve(body, 0, cy, [(0.0, TABLE), (r, TABLE), (r, 3.2), (r - 0.6, 3.8),
                               (0.0, 3.8)])
    mesh.annulus(SILVER, 0, cy, r - 1.9, r - 1.0, 3.8, 4.3)
    cap = Mat("#e0261c", 0.4, 0.5, glow=0.15)
    mesh.revolve(cap, 0, cy, [(r - 2.0, 3.8), (r - 2.2, 6.6), (r - 2.8, 7.0),
                              (0.0, 7.0)])
    # two legs on a small plate between the body and the wire anchors
    mesh.box(Mat("#2a2a2e"), -w + 1.0, -10.6, w - 1.0, cy - r + 0.6, TABLE, 0.2)
    for e, pins in groups(mod).items():
        for _, x, y, z in pins:
            mesh.box(SILVER, x - 0.5, y, x + 0.5, y + 1.6, z - 0.5, z - 0.2)
            mesh.box(SILVER, x - 0.5, y + 1.2, x + 0.5, y + 1.6, 0.2, z - 0.2)
            mesh.rod(SILVER, (x, y + 0.2, z - 0.4), (x, y, z), 0.6, n=12, r1=0.45)


def mdd3a(mesh, d, mod):
    w, h = mod["size"][0] / 2, mod["size"][1] / 2
    lo, top = 0.6, 2.2
    mesh.rbox(Mat("#101c55", 0.3, 0.4), -w + 0.5, -h + 0.5, w - 0.5, h - 0.6, lo, top, 1.5)
    for sx in (-w + 3.0, w - 3.0):
        for sy in (-h + 2.2, h - 2.8):
            mesh.cyl(WHITE, sx, sy, 1.5, TABLE, lo, n=16)
    for sy in (-h + 2.8, h - 2.8):
        mesh.annulus(SILVER, w - 3.0, sy, 1.1, 1.9, top, top + 0.08, n=20)
        mesh.disc(DARK, w - 3.0, sy, 1.1, top + 0.04)
    for e, pins in groups(mod).items():
        screw_terminal(mesh, pins, e, top, 9.4, inward=4.2)
    # unused second motor output along the far edge
    screw_terminal(mesh, [("a", 13.0, -h + 0.8, 6.0), ("b", 18.0, -h + 0.8, 6.0)],
                   (0, -1), top, 9.4)
    text(mesh, SILK, "M2", 20.0, -5.4, top + 0.04, 0.3)
    for cx in (8.5, 17.0):
        mesh.cbox(CHIP, cx, 2.0, 5.6, 5.0, top, top + 1.4)
        mesh.disc(DARK, cx - 1.8, 0.6, 0.5, top + 1.43)
        for i in range(5):
            for sy in (-0.9, 4.9):
                mesh.cbox(SILVER, cx - 2.2 + i * 1.1, sy, 0.5, 0.9, top, top + 0.3)
    mesh.cyl(metal("#a4a8ad"), 20.0, 8.6, 3.0, top, top + 7.0)
    mesh.disc(DARK, 21.3, 8.6, 1.2, top + 7.03)
    for i in range(4):
        x = -6.0 + i * 4.2
        mesh.cbox(SILVER, x, -10.8, 3.4, 3.4, top, top + 1.6)
        mesh.cyl(Mat("#e9e9e4"), x, -10.8, 0.9, top + 1.6, top + 2.4, n=12)
        mesh.cbox(Mat("#ff3b2f", glow=0.7) if i % 2 else Mat("#35ff5a", glow=0.7),
                  x, -7.8, 1.4, 0.8, top, top + 0.6)
    text(mesh, SILK, "MDD3A", 8.0, -3.8, top + 0.04, 0.5)
    text(mesh, SILK, "MAKER", 12.5, 9.0, top + 0.04, 0.24)


def motor(mesh, d, mod):
    zc = TABLE + 7.0
    green = Mat("#126b3c", 0.25, 0.35)
    mesh.box(green, -18.0, -7.0, -16.6, 7.0, TABLE, TABLE + 14.0)
    mesh.rod(BLACK, (-16.6, 0, zc), (-14.8, 0, zc), 5.0, n=32)
    mesh.box(WHITE, -20.6, -4.0, -18.0, 4.0, zc - 1.8, zc + 3.2)
    mesh.rod(SILVER, (-14.8, 0, zc), (-13.8, 0, zc), 5.6, n=40)
    mesh.rod(STEEL, (-13.8, 0, zc), (2.0, 0, zc), 6.5, n=40)
    mesh.rod(SILVER, (-9.6, 0, zc), (-8.0, 0, zc), 6.65, n=40)
    brass = metal("#b9953f")
    mesh.box(brass, 2.0, -6.0, 3.4, 6.0, TABLE, TABLE + 13.2)
    mesh.box(STEEL, 3.4, -5.4, 13.8, 5.4, TABLE + 0.6, TABLE + 12.6)
    mesh.box(brass, 13.8, -6.0, 15.2, 6.0, TABLE, TABLE + 13.2)
    for y in (-5.0, 5.0):
        mesh.rod(brass, (3.4, y, TABLE + 12.6), (13.8, y, TABLE + 12.6), 0.4, n=12)
    for dy, dz in ((-4.4, -4.4), (-4.4, 4.4), (4.4, -4.4), (4.4, 4.4)):
        mesh.rod(SILVER, (15.2, dy, zc + dz), (15.7, dy, zc + dz), 0.9, n=12)
    mesh.rod(brass, (15.2, 0, zc), (17.0, 0, zc), 3.0, n=32)
    mesh.rod(SILVER, (17.0, 0, zc), (23.0, 0, zc), 1.9, n=24)
    mesh.box(SILVER, 18.0, -1.0, 22.9, 1.0, zc + 1.4, zc + 2.05)
    text(mesh, DARK, "FIT0458", 8.6, 0.0, TABLE + 12.64, 0.22, rot=90)
    # lead terminals on the side facing the driver
    for e, pins in groups(mod).items():
        z = pins[0][3]
        edge_box(mesh, green, pins, e, 2.0, 4.0, 0.9, z - 1.4, z - 0.8)
        solder_pads(mesh, pins, z - 0.8)


def servo(mesh, d, mod):
    case = Mat("#151517", 0.35, 0.45)
    t = TABLE
    mesh.rbox(case, -15.0, -9.8, 14.0, 9.8, t, 22.0, 1.0)
    mesh.rbox(case, -15.0, -9.8, 14.0, 9.8, 22.4, 27.0, 1.0)
    mesh.box(DARK, -14.8, -9.6, 13.8, 9.6, 22.0, 22.4)
    for x1, x2 in ((-18.0, -15.0), (14.0, 19.6)):
        mesh.box(case, x1, -9.8, x2, 9.8, 16.0, 18.6)
        cx = (x1 + x2) / 2
        for cy in (-6.6, 6.6):
            mesh.annulus(GOLD, cx, cy, 0.8, 1.45, 18.6, 18.9, n=20)
            mesh.disc(DARK, cx, cy, 0.8, 18.64)
    for sy in (-1, 1):
        mesh.box(Mat("#e8e6dc"), -11.0, sy * 9.8, 10.0, sy * 9.86, 5.0, 13.0)
        mesh.box(Mat("#c8231c"), -11.0, sy * 9.86, 10.0, sy * 9.9, 5.0, 7.0)
    ax = 7.0
    mesh.cyl(case, ax, 0, 6.0, 27.0, 29.6, n=40)
    mesh.cyl(GOLD, ax, 0, 2.9, 29.6, 31.6, n=25)
    horn = Mat("#f4f4ef", 0.3, 0.4)
    mesh.cyl(horn, ax, 0, 3.6, 31.4, 34.0, n=32)
    for dx, dy, length in ((1, 0, 12.0), (-1, 0, 9.0), (0, 1, 9.0), (0, -1, 9.0)):
        px, py = -dy, dx
        mesh.prism(horn, [(ax + px * 2.4, py * 2.4),
                          (ax + dx * length + px * 1.5, dy * length + py * 1.5),
                          (ax + dx * length - px * 1.5, dy * length - py * 1.5),
                          (ax - px * 2.4, -py * 2.4)], 31.8, 33.4)
        for k in (0.55, 0.72, 0.89):
            mesh.disc(DARK, ax + dx * length * k, dy * length * k, 0.5, 33.43, n=12)
    mesh.cyl(SILVER, ax, 0, 1.7, 34.0, 34.5, n=16)
    mesh.cbox(DARK, ax, 0, 2.4, 0.55, 34.5, 34.55)
    text(mesh, SILK, "FS5106B", -3.6, 0.0, 27.05, 0.22, rot=90)
    for e, pins in groups(mod).items():
        edge_box(mesh, PLASTIC, pins, e, 1.6, 3.4, 0.0, 2.8, 6.8)


def strip(mesh, d, mod, rgb):
    """Flexible 6-pixel WS2812B strip lying on the table; long axis y, the
    three solder pads at the anchors (+y end)."""
    w, length = mod["size"]
    t = TABLE
    mesh.box(Mat("#cfd3cc", 0.1, 0.2), -w / 2, -length / 2, w / 2, length / 2,
             t, t + 0.4)
    base = t + 0.4
    pins = [p for g in groups(mod).values() for p in g]
    pad_y = min(p[2] for p in pins)
    led_end = pad_y - 9.0                        # room for pads and pin names
    pitch = (led_end + length / 2) / 6
    body = Mat("#fbfbf6", 0.2, 0.4)
    lens = Mat(rgb, 0.5, 0.6, glow=0.85)
    core = Mat(tuple(min(1.0, c * 0.5 + 0.5) for c in rgb), 0.5, 0.6, glow=1.0)
    for i in range(6):
        y = -length / 2 + pitch * (i + 0.5)
        mesh.cbox(body, 0, y, 5.0, 5.0, base, base + 1.5)
        mesh.cyl(lens, 0, y, 1.95, base + 1.5, base + 1.65, n=24)
        mesh.disc(core, 0, y, 0.9, base + 1.68)
        for x in (-2.75, 2.75):
            for dy in (-1.65, 0.0, 1.65):
                mesh.cbox(SILVER, x, y + dy, 0.5, 0.9, base, base + 0.35)
        if i < 5:
            b = y + pitch / 2
            mesh.cbox(TAN, 3.2, b - 2.2, 1.0, 1.9, base, base + 0.6)
            for x in (-2.8, 0.0, 2.8):
                mesh.cbox(GOLD, x, b, 1.7, 2.0, base, base + 0.04)
            mesh.cbox(DARK, 0, b, w - 0.6, 0.12, base + 0.04, base + 0.06)
    for _, x, y, z in pins:
        mesh.cbox(GOLD, x, y, 1.7, 2.6, base, base + 0.1)
        mesh.rod(SILVER, (x, y, base + 0.08), (x, y, z), 0.75, n=12, r1=0.45)
