"""The Uno (lying on the table) and the parts soldered on the stripboard.

Every builder takes (mesh, d, item). On-board parts are drawn relative to the
first hole of their first pin (z = 0 is the stripboard top); hole offsets come
from design.PARTS, outlines and pads from design.py.
"""

from vrml_core import (Mat, metal, BLACK, PLASTIC, CHIP, WHITE, SILK, SILVER,
                       STEEL, GOLD, DARK, TABLE)
from vrml_text import text

TEAL = Mat("#00737f", 0.25, 0.35)
TAN = Mat("#b08d5a")


def rel_holes(d, part):
    """{pin: [(x, y), ...]} relative to the first hole of the first pin."""
    ox, oy = d.hole_xy(part["holes"]["1"][0])
    return {pin: [(round(d.hole_xy(h)[0] - ox, 3), round(d.hole_xy(h)[1] - oy, 3))
                  for h in hs] for pin, hs in part["holes"].items()}


def _header_groups(pads):
    """Split pads into straight runs at 2.54 mm pitch: [(x1, x2, y, [x])]."""
    rows = {}
    for x, y in pads.values():
        rows.setdefault(y, []).append(x)
    out = []
    for y in sorted(rows):
        xs = sorted(rows[y])
        run = [xs[0]]
        for x in xs[1:]:
            if x - run[-1] > 2.6:
                out.append((run[0] - 1.27, run[-1] + 1.27, y, run))
                run = []
            run.append(x)
        out.append((run[0] - 1.27, run[-1] + 1.27, y, run))
    return out


def uno_r3(mesh, d, module):
    """Uno coordinates (origin pin 1, unrotated). Silkscreen is written with
    rot=90 so it reads horizontally once the footprint is turned 270 deg."""
    pads = d.uno_pads()
    x1, y1, x2, y2 = d.UNO_OUTLINE
    r = x2 - 2.54
    mesh.prism(TEAL, [(x1, y1), (r - 1.6, y1), (r, y1 + 1.6), (r, y1 + 12.7),
                      (x2, y1 + 15.24), (x2, y2 - 5.08), (r, y2 - 2.54), (r, y2),
                      (x1, y2)], TABLE, 0.0)
    s = 0.05
    for hx, hy in d.UNO_HOLES:
        mesh.disc(SILVER, hx, hy, 2.0, s)
        mesh.disc(DARK, hx, hy, 1.4, s + 0.02)
    for a, b, y, xs in _header_groups(pads):
        mesh.box(BLACK, a, y - 1.25, b, y + 1.25, 0.0, d.UNO_HEADER_Z - 0.05)
        for x in xs:
            mesh.cbox(DARK, x, y, 1.0, 1.0, d.UNO_HEADER_Z - 0.05, d.UNO_HEADER_Z)

    # USB-B can and DC jack, both opening towards -x
    ux1, uy1, ux2, uy2 = d.UNO_USB
    h, usb = 10.9, metal("#9ea3a8")
    mesh.box(usb, ux1 + 0.6, uy1, ux2, uy2, 0.0, h)
    for sx in (ux1 + 5.0, ux1 + 10.5):
        mesh.quad(STEEL, sx, uy1 + 1.0, sx + 0.35, uy2 - 1.0, h + 0.03)
    mesh.box(usb, ux1, uy1, ux1 + 0.6, uy1 + 1.4, 0.0, h)
    mesh.box(usb, ux1, uy2 - 1.4, ux1 + 0.6, uy2, 0.0, h)
    mesh.box(usb, ux1, uy1 + 1.4, ux1 + 0.6, uy2 - 1.4, 0.0, 1.8)
    mesh.box(usb, ux1, uy1 + 1.4, ux1 + 0.6, uy2 - 1.4, h - 1.8, h)
    mesh.box(DARK, ux1 + 0.45, uy1 + 1.4, ux1 + 0.6, uy2 - 1.4, 1.8, h - 1.8)
    mesh.box(WHITE, ux1 + 0.1, uy1 + 3.2, ux1 + 0.45, uy2 - 3.2, 4.0, 6.6)
    jx1, jy1, jx2, jy2 = d.UNO_JACK
    cy = (jy1 + jy2) / 2
    mesh.box(PLASTIC, jx1 + 3.5, jy1, jx2, jy2, 0.0, 10.9)
    mesh.box(PLASTIC, jx1, jy1, jx1 + 3.5, jy2, 0.0, 2.6)
    mesh.rod(PLASTIC, (jx1, cy, 6.5), (jx1 + 3.5, cy, 6.5), 4.35)
    mesh.rod(DARK, (jx1, cy, 6.5), (jx1 + 0.12, cy, 6.5), 3.2)
    mesh.rod(SILVER, (jx1, cy, 6.5), (jx1 + 0.2, cy, 6.5), 1.0)

    # ATmega328P in its DIP-28 socket
    cx, cy, w = 19.0, -12.6, 35.0
    mesh.box(BLACK, cx - w / 2 - 0.4, cy - 4.6, cx + w / 2 + 0.4, cy + 4.6, 0.0, 2.0)
    mesh.box(CHIP, cx - w / 2, cy - 3.6, cx + w / 2, cy + 3.6, 2.4, 5.6)
    for i in range(14):
        px = cx - 16.51 + i * 2.54
        for sgn in (-1, 1):
            mesh.box(SILVER, px - 0.3, cy + sgn * 3.6, px + 0.3, cy + sgn * 4.4, 2.0, 3.7)
    mesh.disc(DARK, cx - w / 2 + 1.6, cy, 1.1, 5.63)
    text(mesh, SILK, "ATMEGA328P-PU", cx + 1.0, cy, 5.65, 0.34)

    # USB bridge, crystals, electrolytics, regulator, passives
    mesh.cbox(CHIP, -10.0, -35.5, 6.0, 6.0, 0.0, 1.0)
    for i in range(6):
        o = -1.9 + i * 0.76
        for bx, by, bw, bh in ((-13.4, -35.5 + o, 0.8, 0.35), (-6.6, -35.5 + o, 0.8, 0.35),
                               (-10 + o, -38.9, 0.35, 0.8), (-10 + o, -32.1, 0.35, 0.8)):
            mesh.cbox(SILVER, bx, by, bw, bh, 0.0, 0.35)
    text(mesh, SILK, "16U2", -10.0, -35.5, 1.03, 0.2, rot=90)
    for qx, qy in ((-3.0, -22.0), (-10.0, -28.2)):
        mesh.rbox(SILVER, qx - 4.8, qy - 2.0, qx + 4.8, qy + 2.0, 0.0, 3.4, 1.99, n=6)
        text(mesh, DARK, "16.000", qx, qy, 3.43, 0.2)
    for ex, ey in ((-11.6, -14.5), (-5.0, -6.5)):
        mesh.cbox(BLACK, ex, ey, 6.4, 6.4, 0.0, 0.8)
        mesh.cyl(metal("#a4a8ad"), ex, ey, 3.0, 0.8, 6.4)
        mesh.disc(DARK, ex + 1.4, ey, 1.2, 6.43)
    mesh.cbox(CHIP, -21.0, -17.0, 6.5, 3.6, 0.0, 1.7)
    mesh.cbox(SILVER, -21.0, -20.0, 3.2, 2.0, 0.0, 0.4)
    for px, py in ((-14, -23.0), (-18, -26), (28, -22), (28, -25), (28, -28),
                   (-22, -23), (4, -19.5), (8, -19.5)):
        mesh.cbox(TAN, px, py, 1.9, 1.0, 0.0, 0.7)
        mesh.cbox(SILVER, px - 1.1, py, 0.4, 1.0, 0.0, 0.72)
        mesh.cbox(SILVER, px + 1.1, py, 0.4, 1.0, 0.0, 0.72)
    for ix, iy, horiz in ((35.0, -24.0, False), (-11.0, -43.0, True)):
        nx, ny = (3, 2) if horiz else (2, 3)
        mesh.cbox(BLACK, ix, iy, nx * 2.54, ny * 2.54, 0.0, 2.5)
        for i in range(nx):
            for j in range(ny):
                mesh.cbox(GOLD, ix + (i - (nx - 1) / 2) * 2.54,
                          iy + (j - (ny - 1) / 2) * 2.54, 0.64, 0.64, 2.5, 8.0)
    text(mesh, SILK, "ICSP", 30.8, -20.0, s, 0.22, rot=90)
    mesh.cbox(SILVER, -22.5, -46.5, 6.0, 6.0, 0.0, 3.2)
    mesh.cyl(Mat("#c8231c"), -22.5, -46.5, 1.7, 3.2, 5.0)
    text(mesh, SILK, "RESET", -17.6, -46.5, s, 0.22, rot=90)
    green, amber = Mat("#35ff5a", glow=0.8), Mat("#ffb21c", glow=0.6)
    for name, lx, ly, mat in (("L", -2.2, -42.5, amber), ("TX", -2.2, -37.5, amber),
                              ("RX", -2.2, -33.5, amber), ("ON", 34.0, -37.0, green)):
        mesh.cbox(WHITE, lx, ly, 1.3, 2.0, 0.0, 0.5)
        mesh.cbox(mat, lx, ly, 1.1, 1.2, 0.5, 0.9)
        text(mesh, SILK, name, lx, ly + 3.0, s, 0.2, rot=90)
    for ly, sign in ((-31.0, "+"), (-25.0, "-")):
        mesh.annulus(SILK, 27.5, ly, 2.0, 2.8, 0.0, 0.06, n=32)
        text(mesh, SILK, sign, 27.5, ly, s + 0.02, 0.45, rot=90)
    text(mesh, SILK, "ARDUINO", 11.0, -28.0, s, 0.5, rot=90)
    text(mesh, SILK, "UNO R3", 18.0, -28.0, s, 0.6, rot=90)


def dfplayer(mesh, d, part):
    pads = d.dfplayer_pads()
    x1, y1, x2, y2 = d.DFPLAYER_BODY
    cx = (x1 + x2) / 2
    cols = sorted({x for x, _ in pads.values()})
    ys = [y for _, y in pads.values()]
    for x in cols:
        mesh.box(BLACK, x - 1.25, min(ys) - 1.27, x + 1.25, max(ys) + 1.27, 0.0, 8.5)
        mesh.box(PLASTIC, x - 1.2, min(ys) - 1.2, x + 1.2, max(ys) + 1.2, 8.5, 11.0)
    for x, y in pads.values():
        mesh.cbox(GOLD, x, y, 0.64, 0.64, -3.0, 0.0)
    top = 12.2
    mesh.box(Mat("#1546a8", 0.3, 0.4), x1, y1, x2, y2, 11.0, top)
    for x, y in pads.values():
        mesh.cyl(GOLD, x, y, 0.95, top, top + 0.12, n=14)
        mesh.cyl(SILVER, x, y, 0.55, top, top + 0.8, n=8)
    sx1, sx2, sy1, sy2 = cx - 6.0, cx + 6.0, y1 + 8.0, y2 - 1.0
    mesh.box(metal("#a4a8ad"), sx1, sy1, sx2, sy2, top, top + 1.9)
    mesh.box(DARK, sx1 + 0.8, sy2 - 0.05, sx2 - 0.8, sy2 + 0.35, top + 0.3, top + 1.2)
    for dx in (-3.8, 3.8):
        mesh.quad(STEEL, cx + dx - 1.0, sy1 + 1.0, cx + dx + 1.0, sy1 + 3.2, top + 1.93)
    text(mesh, DARK, "TF CARD", cx, sy1 + 6.6, top + 1.95, 0.24)
    mesh.box(CHIP, cx - 2.8, y1 + 0.7, cx + 2.8, y1 + 4.3, top, top + 1.3)
    mesh.disc(DARK, cx - 2.0, y1 + 1.5, 0.4, top + 1.33)
    for i in range(5):
        for yy in (y1 + 0.4, y1 + 4.7):
            mesh.cbox(SILVER, cx - 2.0 + i, yy, 0.4, 0.7, top, top + 0.3)
    for px in (cx - 5.0, cx + 5.0):
        for py in (y1 + 1.2, y1 + 3.2):
            mesh.cbox(TAN, px, py, 1.8, 1.0, top, top + 0.8)
    text(mesh, SILK, "DFPlayer", cx, y1 + 6.4, top + 0.04, 0.28)


def tact6(mesh, d, part):
    holes = rel_holes(d, part)
    pts = [p for hs in holes.values() for p in hs]
    cx = (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2
    cy = (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2
    for x, y in pts:
        sx = 1 if x > cx else -1
        mesh.box(SILVER, x - 0.35, y - 0.2, x + 0.35, y + 0.2, -3.0, 0.9)
        mesh.box(SILVER, x, y - 0.35, cx + sx * 3.0, y + 0.35, 0.5, 0.9)
    mesh.cbox(PLASTIC, cx, cy, 6.0, 6.0, 0.0, 3.4)
    mesh.cbox(SILVER, cx, cy, 5.8, 5.8, 3.4, 3.7)
    for dx in (-2.1, 2.1):
        for dy in (-2.1, 2.1):
            mesh.cyl(DARK, cx + dx, cy + dy, 0.55, 3.7, 4.0, n=10)
    mesh.cyl(Mat("#e0261c", 0.4, 0.5, glow=0.15), cx, cy, 1.75, 3.7, 6.4, n=28)


def resistor(mesh, d, part):
    holes = rel_holes(d, part)
    (ax, ay), (_, by) = holes["1"][0], holes["2"][0]
    cy = (ay + by) / 2
    for y in (ay, by):
        mesh.rod(SILVER, (ax, y, -3.0), (ax, y, 1.6), 0.3, n=8)
    mesh.rod(SILVER, (ax, ay, 1.6), (ax, by, 1.6), 0.3, n=8)
    mesh.rod(Mat("#d9b98a", 0.2, 0.3), (ax, cy - 3.15, 1.6), (ax, cy + 3.15, 1.6),
             1.25, n=20)
    # 1k, 5 %: brown black red gold
    for y, colour in ((cy - 2.3, "#7a3b12"), (cy - 1.1, "#0a0a0a"),
                      (cy + 0.1, "#d5201a"), (cy + 2.0, "#d4af37")):
        mesh.rod(Mat(colour, 0.2, 0.3), (ax, y, 1.6), (ax, y + 0.6, 1.6), 1.32, n=20)


def capacitor(mesh, d, part):
    holes = rel_holes(d, part)
    (ax, ay), (bx, by) = holes["1"][0], holes["2"][0]
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    for x, y in ((ax, ay), (bx, by)):
        mesh.rod(SILVER, (x, y, -3.0), (x, y, 1.2), 0.35, n=8)
    mesh.cyl(BLACK, cx, cy, 3.8, 0.6, 1.4, n=36)
    mesh.cyl(Mat("#15356e", 0.4, 0.5), cx, cy, 4.0, 1.4, 14.0, n=36)
    mesh.disc(metal("#b8bcc0"), cx, cy, 3.5, 14.04, n=36)
    # pale stripe and minus mark on the side of the minus lead
    sgn = 1 if by >= ay else -1
    mesh.box(Mat("#d9dde4"), cx - 1.1, cy + sgn * 3.75, cx + 1.1, cy + sgn * 4.0,
             1.4, 14.0)
    mesh.quad(DARK, cx - 1.2, cy + sgn * 2.4 - 0.25, cx + 1.2, cy + sgn * 2.4 + 0.25, 14.1)
