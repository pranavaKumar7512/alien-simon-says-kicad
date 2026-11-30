"""Manhattan router for the wiring overlay (plan view, world mm).

A negotiated-congestion A* on a half-pitch grid aligned with the stripboard
holes: parallel runs of different wires are pushed at least two grid steps
(2.54 mm) apart, crossings are allowed, and module bodies, on-board parts,
unrelated used holes and tags cost enough that wires go round them.
"""

import heapq

STEP = 1.27
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))   # index // 2: 0 = x run, 1 = y run
TURN = 3.0
CROSS = 1.0


class Grid:
    def __init__(self, x_ref, y_ref, bounds):
        x1, y1, x2, y2 = bounds
        self.x0 = x_ref - STEP * int((x_ref - x1) / STEP + 1)
        self.y0 = y_ref - STEP * int((y_ref - y1) / STEP + 1)
        self.nx = int((x2 - self.x0) / STEP) + 2
        self.ny = int((y2 - self.y0) / STEP) + 2
        n = self.nx * self.ny
        self.cost = [0.0] * n
        self.occ = [[0] * n, [0] * n]
        self.near = [[0] * n, [0] * n]      # occupancy of self and neighbours
        self.hist = [[0.0] * n, [0.0] * n]

    def cell(self, x, y):
        return (int(round((x - self.x0) / STEP)), int(round((y - self.y0) / STEP)))

    def xy(self, c):
        return (self.x0 + c[0] * STEP, self.y0 + c[1] * STEP)

    def add_rect(self, rect, weight, grow):
        i1, j1 = self.cell(rect[0] - grow, rect[1] - grow)
        i2, j2 = self.cell(rect[2] + grow, rect[3] + grow)
        for j in range(max(j1, 0), min(j2 + 1, self.ny)):
            for i in range(max(i1, 0), min(i2 + 1, self.nx)):
                x, y = self.xy((i, j))
                if rect[0] - grow <= x <= rect[2] + grow and \
                        rect[1] - grow <= y <= rect[3] + grow:
                    self.cost[j * self.nx + i] += weight

    def mark(self, nodes, sign):
        """nodes: set of (index, orientation)."""
        for k, o in nodes:
            self.occ[o][k] += sign
            across = self.nx if o == 0 else 1
            for q in (k - across, k, k + across):
                if 0 <= q < len(self.near[o]):
                    self.near[o][q] += sign

    def astar(self, start, start_dir, goal, goal_dir, own, pres):
        """Cheapest path of cells; `own` = {cell index: cost to ignore}."""
        nx, ny = self.nx, self.ny
        cost, occ, near, hist = self.cost, self.occ, self.near, self.hist
        gk = goal[1] * nx + goal[0]
        sk = start[1] * nx + start[0]
        s0 = sk * 4 + start_dir
        best = {s0: 0.0}
        came = {}
        heap = [(0.0, 0.0, s0)]
        done = None
        while heap:
            _, g, s = heapq.heappop(heap)
            if g > best[s]:
                continue
            k, d = divmod(s, 4)
            if k == gk and (goal_dir is None or d == goal_dir):
                done = s
                break
            i, j = k % nx, k // nx
            for nd in range(4):
                if nd == (d ^ 1):
                    continue
                a, b = i + DIRS[nd][0], j + DIRS[nd][1]
                if not (0 <= a < nx and 0 <= b < ny):
                    continue
                q = b * nx + a
                o = nd // 2
                step = 1.0 + cost[q] - own.get(q, 0.0)
                step += pres * near[o][q] + hist[o][q]
                step += CROSS * occ[1 - o][q]
                if nd != d:
                    step += TURN + pres * (occ[0][k] + occ[1][k]) \
                        + pres * near[o][k]
                ns = q * 4 + nd
                ng = g + step
                if ng < best.get(ns, 1e18):
                    best[ns] = ng
                    came[ns] = s
                    h = abs(a - goal[0]) + abs(b - goal[1])
                    if a != goal[0] and b != goal[1]:
                        h += TURN
                    heapq.heappush(heap, (ng + h, ng, ns))
        if done is None:
            raise RuntimeError("no route")
        path = [done]
        while path[-1] != s0:
            path.append(came[path[-1]])
        return [(s // 4 % nx, s // 4 // nx) for s in reversed(path)]


def nodes_of(grid, cells):
    """{(index, orientation)} used by a cell path (corners count for both)."""
    out = set()
    for a, b in zip(cells, cells[1:]):
        o = 0 if a[1] == b[1] else 1
        for c in (a, b):
            out.add((c[1] * grid.nx + c[0], o))
    return out


def route(grid, jobs, rounds=30):
    """jobs: dicts with stub0 [cells], dir0, goal, goal_dir, stub1 [cells],
    own {index: cost}. Adds job["cells"]. Returns remaining conflict count."""
    used = [set() for _ in jobs]
    for n, job in enumerate(jobs):
        used[n] = nodes_of(grid, job["stub0"]) | nodes_of(grid, job["stub1"])
        grid.mark(used[n], 1)
    pres, left = 6.0, 0
    for it in range(rounds):
        changed = 0
        for n, job in enumerate(jobs):
            grid.mark(used[n], -1)
            mid = grid.astar(job["stub0"][-1], job["dir0"], job["goal"],
                             job["goal_dir"], job["own"], pres)
            cells = job["stub0"][:-1] + mid + job["stub1"][::-1][1:]
            if cells != job.get("cells"):
                changed += 1
            job["cells"] = cells
            used[n] = nodes_of(grid, cells)
            grid.mark(used[n], 1)
        left = 0
        for n, job in enumerate(jobs):
            grid.mark(used[n], -1)
            for k, o in used[n]:
                if grid.near[o][k]:
                    left += 1
                    grid.hist[o][k] += 1.5
            grid.mark(used[n], 1)
        if not left:
            break
        pres = min(pres * 1.4, 600.0)
    if not left:
        # straighten detours: forget the congestion history and re-route each
        # wire alone with crowding all but forbidden
        for table in grid.hist:
            table[:] = [0.0] * len(table)
        for _ in range(3):
            for n, job in enumerate(jobs):
                grid.mark(used[n], -1)
                mid = grid.astar(job["stub0"][-1], job["dir0"], job["goal"],
                                 job["goal_dir"], job["own"], 5000.0)
                cells = job["stub0"][:-1] + mid + job["stub1"][::-1][1:]
                fresh = nodes_of(grid, cells)
                if not any(grid.near[o][k] for k, o in fresh):
                    job["cells"], used[n] = cells, fresh
                grid.mark(used[n], 1)
    return left


def best_route(make_grid, jobs):
    """Route with several fixed wire orders; keep the one with no crowding and
    the least length plus bends. Returns the winning jobs (with "cells")."""
    def length(j):
        return abs(j["goal"][0] - j["stub0"][-1][0]) +             abs(j["goal"][1] - j["stub0"][-1][1])

    orders = [("bottom up", lambda j: (-j["goal"][1], j["goal"][0])),
              ("long first", lambda j: (-length(j), j["stub0"][0]))]
    best = None
    for name, key in orders:
        trial = sorted((dict(j) for j in jobs), key=key)
        left = route(make_grid(), trial)
        score = 0
        for j in trial:
            c = j["cells"]
            bends = sum((b[0] - a[0], b[1] - a[1]) != (e[0] - b[0], e[1] - b[1])
                        for a, b, e in zip(c, c[1:], c[2:]))
            score += len(c) + 4 * bends
        print("  order %-18s crowded %d, length+bends %d" % (name, left, score))
        if best is None or (left, score) < best[0]:
            best = ((left, score), trial)
    return best[1]


def corners(grid, cells):
    """Cell path -> corner points in mm."""
    pts = [grid.xy(cells[0])]
    for a, b, c in zip(cells, cells[1:], cells[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            pts.append(grid.xy(b))
    pts.append(grid.xy(cells[-1]))
    return pts


def snap_end(pts, exact):
    """Move the first straight run onto the exact end coordinate."""
    pts = list(pts)
    horizontal = abs(pts[0][1] - pts[1][1]) < 1e-6
    keep = pts[1]
    pts[0] = exact
    if horizontal:
        pts[1] = (keep[0], exact[1])
    else:
        pts[1] = (exact[0], keep[1])
    if len(pts) == 2 or (abs(pts[1][0] - pts[2][0]) > 1e-6 and
                         abs(pts[1][1] - pts[2][1]) > 1e-6):
        # the following run is not square to the moved one: keep a small jog
        pts.insert(2, keep)
    return [p for i, p in enumerate(pts)
            if i == 0 or abs(p[0] - pts[i - 1][0]) + abs(p[1] - pts[i - 1][1]) > 1e-6]
