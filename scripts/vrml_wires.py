"""3D geometry of the overlay: elevated wires, board links and bus wires.

x runs travel high (Z_X) and y runs low (Z_Y), so any two wires that cross in
the top view are separated in height. Rings are only placed at bends.
"""

import math

from vrml_core import Mat, metal, BLACK, GOLD, TABLE

R = 0.6              # wire radius (1.2 mm tube)
Z_X, Z_Y = 13.0, 9.0
SHORT_RUN = 4.0      # runs shorter than this keep their neighbour's height
LIGHT = ("#FFFFFF", "#C4A484")      # get a dark edge so they show on tan
DARKEST = ("#000000",)               # get a pale edge to show off the board


def wire_mat(colour):
    if colour == "#000000":
        return Mat("#101012", 0.45, 0.5)
    return Mat(colour, 0.35, 0.45, glow=0.12)


def run_heights(pts, keep=()):
    zs, lens = [], []
    for a, b in zip(pts, pts[1:]):
        zs.append(Z_X if abs(a[1] - b[1]) < 1e-6 else Z_Y)
        lens.append(abs(a[0] - b[0]) + abs(a[1] - b[1]))
    for i in range(len(zs)):
        if lens[i] < SHORT_RUN and i not in keep:
            near = [j for j in (i - 1, i + 1) if 0 <= j < len(zs)]
            if near:
                j = max(near, key=lambda j: lens[j])
                if lens[j] >= SHORT_RUN:
                    zs[i] = zs[j]
    return zs


def _toward(a, b, dist):
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    f = min(dist / n, 0.45) if n else 0.0
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def path3d(pts, zs, start, end):
    """start/end: (z, kind) with kind 'hole', 'header', 'pad' or 'terminal'."""
    out = []

    def lead(p, q, z0, kind, z):
        """From the attachment at p up to run height z, heading towards q."""
        if kind in ("hole", "header"):
            a = _toward(p, q, 1.0)
            # a header wire always leaves through the top of its housing
            top = max(z - 1.0, z0 + 2.8) if kind == "header" else z - 1.0
            return [(p[0], p[1], z0), (p[0], p[1], top), (a[0], a[1], z)]
        a = _toward(p, q, 1.8)
        b = _toward(p, q, 3.8)
        return [(p[0], p[1], z0), (a[0], a[1], z0), (b[0], b[1], z)]

    out += lead(pts[0], pts[1], start[0], start[1], zs[0])
    for i in range(1, len(pts) - 1):
        a = _toward(pts[i], pts[i - 1], 1.0)
        b = _toward(pts[i], pts[i + 1], 1.0)
        z1, z2 = zs[i - 1], zs[i]
        out += [(a[0], a[1], z1), (pts[i][0], pts[i][1], (z1 + z2) / 2),
                (b[0], b[1], z2)]
    out += lead(pts[-1], pts[-2], end[0], end[1], zs[-1])[::-1]
    clean = [out[0]]
    for p in out[1:]:
        if math.dist(p, clean[-1]) > 0.05:
            clean.append(p)
    return clean


def draw_wire(mesh, path, colour):
    mesh.tube(wire_mat(colour), path, R, n=8)
    if colour in LIGHT + DARKEST:
        dark = Mat("#202022" if colour in LIGHT else "#a9abb0", 0.0, 0.1)
        for a, b in zip(path, path[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            n = math.hypot(dx, dy)
            if n < 0.5:
                continue
            ox, oy = -dy / n * (R + 0.28), dx / n * (R + 0.28)
            # tilted ribbon just under the wire, seen as a thin outline
            f = [(a[0] + ox, -(a[1] + oy), a[2] - R), (b[0] + ox, -(b[1] + oy), b[2] - R),
                 (b[0] - ox, -(b[1] - oy), b[2] - R), (a[0] - ox, -(a[1] - oy), a[2] - R)]
            u = (f[1][0] - f[0][0], f[1][1] - f[0][1])
            v = (f[3][0] - f[0][0], f[3][1] - f[0][1])
            if u[0] * v[1] - u[1] * v[0] < 0:
                f.reverse()
            mesh._faces(dark, [f])


def dupont(mesh, x, y, z):
    mesh.cbox(BLACK, x, y, 2.1, 2.1, z, z + 2.4)


def dot(mesh, x, y, colour):
    """Landing mark: same colour as the wire, ringed for light colours."""
    if colour in LIGHT:
        mesh.disc(Mat("#202022"), x, y, 1.2, 0.07, n=20)
    mesh.disc(wire_mat(colour), x, y, 0.95, 0.1, n=20)


def link(mesh, a, b, colour):
    """Flat insulated wire link on the component side."""
    ax, ay = a
    bx, by = b
    ux, uy = _toward(a, b, 1.1)
    vx, vy = _toward(b, a, 1.1)
    mesh.tube(wire_mat(colour), [(ax, ay, -0.2), (ax, ay, 0.6), (ux, uy, 1.25),
                                 (vx, vy, 1.25), (bx, by, 0.6), (bx, by, -0.2)],
              R, n=8)
    dot(mesh, ax, ay, colour)
    dot(mesh, bx, by, colour)


def bus(mesh, a, b):
    """Heavy tinned wire soldered along a strip on the copper side."""
    tin = metal("#d2d4d6")
    z = -2.4
    mesh.tube(tin, [(a[0], a[1], TABLE), (a[0], a[1], z), (a[0] + 0.9, a[1], z - 0.05),
                    (b[0] - 0.9, b[1], z - 0.05), (b[0], b[1], z), (b[0], b[1], TABLE)],
              0.8, n=10)
    x = a[0] + 7.62
    while x < b[0] - 3.0:
        mesh.cyl(tin, x, a[1], 1.15, z - 0.2, TABLE, n=12)
        x += 7.62
