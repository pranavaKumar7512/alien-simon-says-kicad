"""Flat label plates for the wiring overlay: sizing, placement and drawing."""

import math

from vrml_core import Mat, TABLE
from vrml_text import GLYPHS, text, width

PLATE = Mat("#fbfaf2", 0.0, 0.05, glow=0.35)
NAME_PLATE = Mat("#ffe27a", 0.0, 0.05, glow=0.3)
EDGE = Mat("#17171a", 0.0, 0.05)
INK = Mat("#0b0b0d", 0.0, 0.05)

TAG_H, TAG_PX = 2.2, 0.24
NAME_H, NAME_PX = 3.8, 0.42
HOLE_R = 0.95


def overlap(a, b, gap=0.0):
    return (a[0] < b[2] + gap and b[0] < a[2] + gap and
            a[1] < b[3] + gap and b[1] < a[3] + gap)


def hole_rect(h):
    return (h[0] - HOLE_R, h[1] - HOLE_R, h[0] + HOLE_R, h[1] + HOLE_R)


class Label:
    def __init__(self, string, kind):
        missing = [c for c in string if c not in GLYPHS]
        assert not missing, "font has no glyph for %r in %r" % (missing, string)
        self.string, self.kind = string, kind      # 'hole', 'pin' or 'name'
        self.h, self.px = (NAME_H, NAME_PX) if kind == "name" else (TAG_H, TAG_PX)
        self.w = width(string, self.px) + 0.8
        self.rect, self.rot, self.leader, self.z = None, 0, None, 0.0

    def place(self, cx, cy, rot):
        w, h = (self.h, self.w) if rot else (self.w, self.h)
        self.rot = rot
        self.rect = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        return self

    def draw(self, mesh):
        x1, y1, x2, y2 = self.rect
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        z = self.z
        if self.leader:
            (ax, ay), (bx, by) = self.leader
            n = math.hypot(bx - ax, by - ay) or 1.0
            ox, oy = -(by - ay) / n * 0.16, (bx - ax) / n * 0.16
            mesh.flat(EDGE, [(ax + ox, ay + oy), (bx + ox, by + oy),
                             (bx - ox, by - oy), (ax - ox, ay - oy)], z - 0.02)
        mesh.quad(EDGE, x1 - 0.12, y1 - 0.12, x2 + 0.12, y2 + 0.12, z)
        mesh.quad(NAME_PLATE if self.kind == "name" else PLATE, x1, y1, x2, y2, z + 0.04)
        text(mesh, INK, self.string, cx, cy, z + 0.08, self.px, rot=self.rot)


class Placer:
    """Greedy placement against everything already on the table."""

    def __init__(self, board, holes, bodies):
        self.board = board              # (x1, y1, x2, y2)
        self.holes = holes              # [(x, y)] used holes
        self.bodies = bodies            # [rect]
        self.rects = []                 # placed label rects
        self.wires = []                 # [rect] of wire runs in plan view

    def free(self, rect, ignore_hole=None):
        if any(overlap(rect, r, 0.3) for r in self.rects):
            return False
        if any(overlap(rect, hole_rect(h), 0.1) for h in self.holes):
            return False
        if any(overlap(rect, r, 0.25) for r in self.bodies):
            return False
        return not any(overlap(rect, r, 0.05) for r in self.wires)

    def height(self, rect):
        """Table level beside the board, board level on it."""
        return 0.14 if overlap(rect, self.board) else TABLE + 0.1

    def commit(self, label, z=None):
        label.z = self.height(label.rect) if z is None else z
        self.rects.append(label.rect)

    def beside_hole(self, label, hole, prefer):
        """Put `label` in the free space nearest `hole`; prefer = (dx, dy)
        direction of the side to favour. Adds a leader when it is not next to
        the hole."""
        hx, hy = hole
        found = []
        for rot in (0, 90):
            w, h = (label.h, label.w) if rot else (label.w, label.h)
            for ix in range(-30, 31):
                for iy in range(-30, 31):
                    cx, cy = hx + ix * 0.635, hy + iy * 0.635
                    # offsets are of the rectangle centre; push by half size
                    cx += (w / 2 + 0.55) * (ix > 0) - (w / 2 + 0.55) * (ix < 0)
                    cy += (h / 2 + 0.55) * (iy > 0) - (h / 2 + 0.55) * (iy < 0)
                    rect = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                    dx = max(rect[0] - hx, 0, hx - rect[2])
                    dy = max(rect[1] - hy, 0, hy - rect[3])
                    gap = math.hypot(dx, dy)
                    if gap < 1.1 or gap > 24:
                        continue
                    vx, vy = cx - hx, cy - hy
                    n = math.hypot(vx, vy) or 1.0
                    away = 1.0 - (vx * prefer[0] + vy * prefer[1]) / n
                    inline = min(abs(cy - hy), abs(cx - hx))
                    score = gap * (1.0 if gap < 2.0 else 2.2) + 2.0 * away \
                        + (1.2 if rot else 0.0) + 1.5 * inline
                    found.append((score, cx, cy, rot, gap))
        found.sort()
        for _, cx, cy, rot, gap in found:
            label.place(cx, cy, rot)
            if not self.free(label.rect):
                continue
            if gap > 1.9:
                x1, y1, x2, y2 = label.rect
                tx, ty = min(max(hx, x1), x2), min(max(hy, y1), y2)
                n = math.hypot(tx - hx, ty - hy)
                a = (hx + (tx - hx) / n * 1.0, hy + (ty - hy) / n * 1.0)
                if not self.leader_ok(a, (tx, ty)):
                    continue
                label.leader = (a, (tx, ty))
            self.commit(label)
            return True
        return False

    def leader_ok(self, a, b):
        n = int(math.dist(a, b) / 0.4) + 1
        for i in range(n):
            x = a[0] + (b[0] - a[0]) * i / n
            y = a[1] + (b[1] - a[1]) * i / n
            dot_ = (x - 0.1, y - 0.1, x + 0.1, y + 0.1)
            if any(overlap(dot_, r) for r in self.rects):
                return False
            if any(math.hypot(x - h[0], y - h[1]) < HOLE_R - 0.15 for h in self.holes):
                return False
        return True

    def around(self, label, body):
        """Name plate just outside a module outline."""
        x1, y1, x2, y2 = body
        found = []
        for k in range(0, 40):
            gap = 1.0 + k * 0.8
            for s in range(-40, 41):
                slide = s * 1.0
                for side, (cx, cy, rot) in enumerate((
                        ((x1 + x2) / 2 + slide, y2 + gap + label.h / 2, 0),
                        ((x1 + x2) / 2 + slide, y1 - gap - label.h / 2, 0),
                        (x1 - gap - label.h / 2, (y1 + y2) / 2 + slide, 90),
                        (x2 + gap + label.h / 2, (y1 + y2) / 2 + slide, 90))):
                    found.append((3 * gap + abs(slide) + (4 if rot else 0) + side * 0.1,
                                  cx, cy, rot))
        found.sort()
        for _, cx, cy, rot in found:
            label.place(cx, cy, rot)
            if self.free(label.rect):
                self.commit(label)
                return True
        return False
