"""Tiny VRML2 mesh builder for KiCad 3D models.

Callers author in footprint-local millimetres (x right, y DOWN, z up from the
board top). Every point is mirrored to a right-handed frame (x, -y, z) as it
enters the mesh, so all face winding is done with ordinary right-hand-rule
maths and faces point outwards. Output units: 1 VRML unit = 2.54 mm.
"""

import math

UNIT = 2.54
TABLE = -1.6  # table surface; the stripboard top is z = 0
CREASE = 0.7  # radians: rounded things shade smooth, box edges stay hard


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


class Mat:
    def __init__(self, color, spec=0.15, shine=0.3, glow=0.0, alpha=1.0):
        self.color = rgb(color) if isinstance(color, str) else tuple(color)
        self.spec, self.shine, self.glow, self.alpha = spec, shine, glow, alpha

    def key(self):
        return (tuple(round(c, 3) for c in self.color), self.spec, self.shine,
                self.glow, self.alpha)


def metal(color):
    return Mat(color, spec=0.8, shine=0.6)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    n = math.sqrt(dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0.0, 0.0, 0.0)


def m(p):
    """Footprint-local mm -> right-handed model mm (also its own inverse)."""
    return (p[0], -p[1], p[2])


def _area2(poly):
    return sum(a[0] * b[1] - b[0] * a[1]
               for a, b in zip(poly, poly[1:] + poly[:1]))


def _ear_clip(poly):
    """Triangulate a simple CCW polygon; returns index triples."""
    idx = list(range(len(poly)))
    tris = []

    def turn(a, b, c):
        return ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))

    while len(idx) > 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i], poly[j], poly[l]
            if turn(a, b, c) <= 1e-9:
                continue
            if any(turn(a, b, poly[q]) >= 0 and turn(b, c, poly[q]) >= 0 and
                   turn(c, a, poly[q]) >= 0 for q in idx if q not in (i, j, l)):
                continue
            tris.append((i, j, l))
            idx.pop(k)
            break
        else:
            raise ValueError("cannot triangulate polygon")
    tris.append(tuple(idx))
    return tris


class Mesh:
    def __init__(self):
        self.groups = {}  # (matkey, tag) -> [Mat, [faces of model-mm points]]
        self.tag = "body"

    # -- low level -----------------------------------------------------------
    def _faces(self, mat, faces):
        g = self.groups.setdefault((mat.key(), self.tag), [mat, []])
        g[1].extend(faces)

    def _solid(self, mat, faces):
        """Add a closed solid and prove its faces point outwards."""
        vol = 0.0
        o = faces[0][0]
        for f in faces:
            for i in range(1, len(f) - 1):
                vol += dot(sub(f[0], o), cross(sub(f[i], o), sub(f[i + 1], o)))
        assert vol > 0, "inside-out or empty solid (volume %.4f)" % (vol / 6)
        self._faces(mat, faces)

    # -- primitives (arguments in footprint mm) ------------------------------
    def prism(self, mat, pts, z1, z2):
        """Extrude a footprint-plane polygon from z1 to z2."""
        poly = [(x, -y) for x, y in pts]
        if _area2(poly) < 0:
            poly.reverse()
        lo = [(x, y, z1) for x, y in poly]
        hi = [(x, y, z2) for x, y in poly]
        faces = []
        for a, b, c in _ear_clip(poly):
            faces.append([hi[a], hi[b], hi[c]])
            faces.append([lo[c], lo[b], lo[a]])
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            faces.append([lo[i], lo[j], hi[j], hi[i]])
        self._solid(mat, faces)

    def box(self, mat, x1, y1, x2, y2, z1, z2):
        x1, x2 = sorted((x1, x2))
        y1, y2 = sorted((y1, y2))
        z1, z2 = sorted((z1, z2))
        self.prism(mat, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)], z1, z2)

    def cbox(self, mat, cx, cy, w, h, z1, z2):
        self.box(mat, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, z1, z2)

    def rbox(self, mat, x1, y1, x2, y2, z1, z2, r, n=4):
        """Box with rounded vertical corners."""
        pts = []
        for cx, cy, a0 in ((x2 - r, y2 - r, 0), (x1 + r, y2 - r, 90),
                           (x1 + r, y1 + r, 180), (x2 - r, y1 + r, 270)):
            for k in range(n + 1):
                a = math.radians(a0 + 90.0 * k / n)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.prism(mat, pts, z1, z2)

    def rod(self, mat, p0, p1, r, n=20, r1=None):
        """Capped cylinder / cone between two footprint-space points."""
        a, b = m(p0), m(p1)
        r1 = r if r1 is None else r1
        t = norm(sub(b, a))
        ref = (0.0, 0.0, 1.0) if abs(t[2]) < 0.9 else (1.0, 0.0, 0.0)
        u = norm(cross(t, ref))
        v = cross(t, u)
        ring = [add(mul(u, math.cos(2 * math.pi * k / n)),
                    mul(v, math.sin(2 * math.pi * k / n))) for k in range(n)]
        A = [add(a, mul(d, r)) for d in ring]
        B = [add(b, mul(d, r1)) for d in ring]
        faces = [[A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]] for k in range(n)]
        faces.append(A[::-1])
        faces.append(B)
        self._solid(mat, faces)

    def cyl(self, mat, cx, cy, r, z1, z2, n=24):
        self.rod(mat, (cx, cy, z1), (cx, cy, z2), r, n)

    def revolve(self, mat, cx, cy, profile, n=48, closed=False):
        """Lathe a [(r, z)] profile about a vertical axis. Faces point to the
        right of the profile direction in the (r, z) half-plane, so go
        outwards along bottoms, up outer walls and inwards along tops."""
        c = m((cx, cy, 0))
        pts = list(profile) + ([profile[0]] if closed else [])
        rings = [[(c[0] + r * math.cos(2 * math.pi * k / n),
                   c[1] + r * math.sin(2 * math.pi * k / n), z)
                  for k in range(n)] for r, z in pts]
        faces = []
        for i in range(len(pts) - 1):
            for k in range(n):
                q = [rings[i][k], rings[i][(k + 1) % n],
                     rings[i + 1][(k + 1) % n], rings[i + 1][k]]
                if pts[i][0] < 1e-9:
                    q = [q[0], q[2], q[3]]
                elif pts[i + 1][0] < 1e-9:
                    q = q[:3]
                faces.append(q)
        if closed:
            self._solid(mat, faces)
        else:
            self._faces(mat, faces)

    def annulus(self, mat, cx, cy, r1, r2, z1, z2, n=48):
        self.revolve(mat, cx, cy, [(r1, z1), (r2, z1), (r2, z2), (r1, z2)],
                     n, closed=True)

    def quad(self, mat, x1, y1, x2, y2, z, up=True):
        """Flat rectangle parallel to the board, facing +z (or -z)."""
        x1, x2 = sorted((x1, x2))
        y1, y2 = sorted((y1, y2))
        f = [(x1, -y2, z), (x2, -y2, z), (x2, -y1, z), (x1, -y1, z)]
        self._faces(mat, [f if up else f[::-1]])

    def flat(self, mat, pts, z):
        """Flat convex polygon facing up."""
        poly = [(x, -y, z) for x, y in pts]
        if _area2([(a, b) for a, b, _ in poly]) < 0:
            poly.reverse()
        self._faces(mat, [poly])

    def disc(self, mat, cx, cy, r, z, n=24, up=True):
        c = m((cx, cy, z))
        f = [(c[0] + r * math.cos(2 * math.pi * k / n),
              c[1] + r * math.sin(2 * math.pi * k / n), z) for k in range(n)]
        self._faces(mat, [f if up else f[::-1]])

    def tube(self, mat, path, r, n=8):
        """Capped round tube along a footprint-space polyline."""
        p = [m(q) for q in path]
        tangents = []
        for i in range(len(p)):
            a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
            tangents.append(norm(sub(b, a)))
        t = tangents[0]
        ref = (0.0, 0.0, 1.0) if abs(t[2]) < 0.9 else (1.0, 0.0, 0.0)
        u = norm(cross(t, ref))
        rings = []
        for i, t in enumerate(tangents):
            u = norm(sub(u, mul(t, dot(u, t))))  # parallel transport
            v = cross(t, u)
            rings.append([add(p[i], add(mul(u, r * math.cos(2 * math.pi * k / n)),
                                        mul(v, r * math.sin(2 * math.pi * k / n))))
                          for k in range(n)])
        faces = []
        for i in range(len(p) - 1):
            for k in range(n):
                faces.append([rings[i][k], rings[i][(k + 1) % n],
                              rings[i + 1][(k + 1) % n], rings[i + 1][k]])
        faces.append(rings[0][::-1])
        faces.append(rings[-1])
        self._solid(mat, faces)

    # -- queries / output ----------------------------------------------------
    def bbox(self, tag=None):
        """(xmin, ymin, zmin, xmax, ymax, zmax) in footprint mm."""
        pts = [m(q) for (k, t), (_, faces) in self.groups.items()
               if tag is None or t == tag for f in faces for q in f]
        if not pts:
            return None
        return tuple(min(c) for c in zip(*pts)) + tuple(max(c) for c in zip(*pts))

    def write(self, path, title):
        out = ["#VRML V2.0 utf8", "# %s - generated by scripts/gen_3d.py" % title,
               "# 1 unit = 2.54 mm; x right, y up (footprint -y), z up"]
        for mat, faces in self.groups.values():
            index, points, polys = {}, [], []
            for f in faces:
                poly = []
                for q in f:
                    k = "%.4f %.4f %.4f" % tuple(c / UNIT + 0.0 for c in q)
                    if k not in index:
                        index[k] = len(points)
                        points.append(k)
                    if index[k] not in poly:
                        poly.append(index[k])
                if len(poly) >= 3:
                    polys.append(",".join(map(str, poly)) + ",-1")
            c = mat.color
            out.append(
                "Shape {\n appearance Appearance { material Material {\n"
                "  diffuseColor %.3f %.3f %.3f\n  specularColor %.2f %.2f %.2f\n"
                "  emissiveColor %.3f %.3f %.3f\n  ambientIntensity 0.3\n"
                "  shininess %.2f\n  transparency %.2f } }"
                % (c[0], c[1], c[2], mat.spec, mat.spec, mat.spec,
                   c[0] * mat.glow, c[1] * mat.glow, c[2] * mat.glow,
                   mat.shine, 1.0 - mat.alpha))
            out.append(" geometry IndexedFaceSet {\n  creaseAngle %.2f\n"
                       "  coord Coordinate { point [" % CREASE)
            out.append(",\n".join(points))
            out.append("  ] }\n  coordIndex [")
            out.append("\n".join(polys))
            out.append("  ] } }")
        with open(path, "w", newline="\n") as fh:
            fh.write("\n".join(out) + "\n")


# shared materials
BLACK = Mat("#141414", 0.12, 0.2)
PLASTIC = Mat("#1d1d1f", 0.25, 0.35)
CHIP = Mat("#26262a", 0.2, 0.3)
WHITE = Mat("#f2f2ee")
SILK = Mat("#f4f6f6", 0.05, 0.1, glow=0.15)
SILVER = metal("#c4c7ca")
STEEL = metal("#8b8f94")
GOLD = metal("#d9ad3c")
DARK = Mat("#08080a", 0.02, 0.05)
