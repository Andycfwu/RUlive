"""Parametric facade study. Distances and station heights in metres."""

from export import *
import random

rng = random.Random(4179)


def plane(group, m, g, h, up=True):
    for t in polygons(g):
        if not up:
            t = t[::-1]
        tri(group, m, [xyz(x, y, h) for x, y in t])


class Wall:
    def __init__(self, p, q, name):
        self.p = np.array(p)
        self.L = np.linalg.norm(np.subtract(q, p))
        self.t = np.subtract(q, p) / self.L
        self.n = self.t[::-1] * [1, -1]
        self.group = name
        self.holes = []

    def pt(self, u, z, d):
        return xyz(*(self.p + self.t * u + self.n * d), z)

    def face(self, m, *pts):
        a, b = (14.75, 7.0456) if m == "Copper" else (3.12, 3.2)
        uv = [((u + self.p @ self.t + d) / a, (40.53 - z) / b) for u, z, d in pts]
        if len({z for u, z, d in pts}) == 1:
            uv = [(u / a, d / b) for u, z, d in pts]
        tri(self.group, m, [self.pt(*p) for p in pts], uv)

    def flat(self, m, l, r, b, h, d):
        self.face(m, (l, b, d), (r, b, d), (r, h, d), (l, h, d))

    def bar(self, m, l, r, b, h, d, e=-0.01, closed=False):
        self.flat(m, l, r, b, h, d)
        self.face(m, (l, b, e), (l, b, d), (l, h, d), (l, h, e))
        self.face(m, (r, b, d), (r, b, e), (r, h, e), (r, h, d))
        self.face(m, (l, h, d), (r, h, d), (r, h, e), (l, h, e))
        self.face(m, (l, b, e), (r, b, e), (r, b, d), (l, b, d))
        if closed:
            self.flat(m, r, l, b, h, e)

    def cut(self, l, r, b, h):
        assert 0 <= l < r <= self.L, (self.group, l, r, self.L)
        hole = box(l, b, r, h)
        assert all(not hole.intersection(k).area for k in self.holes), (
            self.group,
            l,
            r,
            b,
            h,
        )
        self.holes.append(hole)

    def fill(self, m, l, r, b, h):
        g = box(l, b, r, h)
        for k in self.holes:
            g = g - k
        for t in polygons(g):
            self.face(m, *[(u, z, 0) for u, z in t])

    def light(self, l, r, b, h, d=-0.121, vent=True):
        # dark rubber surround, glazing, applied aluminum profiles and vent rail
        self.flat("Reveal", l, r, b, h, d)
        m = rng.choices(["Glass", "Pale", "Shade"], [6, 3, 1])[0]
        self.flat(m, l + 0.071, r - 0.071, b + 0.072, h - 0.071, d + 0.008)
        if rng.random() < 0.45 and vent:
            end = h - rng.uniform(0.21, 0.82)
            self.flat("Shade", l + 0.071, r - 0.071, end, h - 0.071, d + 0.012)
            for y in np.arange(end, h - 0.083, 0.049):
                self.flat("Pale", l + 0.071, r - 0.071, y, y + 0.009, d + 0.014)
        for x in [l, r - 0.054]:
            self.flat("Silver", x, x + 0.054, b, h, d + 0.024)
        for y in [b, h - 0.054]:
            self.flat("Silver", l + 0.054, r - 0.054, y, y + 0.054, d + 0.024)
        split = l + (r - l) * (0.5 if r - l > 1.78 else 0.68)
        if r - l > 1.03:
            self.bar(
                "Silver",
                split - 0.03,
                split + 0.03,
                b + 0.054,
                h - 0.054,
                d + 0.039,
                d + 0.013,
            )
        if vent:
            self.bar(
                "Silver",
                l + 0.054,
                split - 0.03 if r - l > 1.03 else r - 0.054,
                b + 0.34,
                b + 0.394,
                d + 0.037,
                d + 0.013,
            )

    def window(self, x, w, z, h=1.8):
        l = x - w / 2
        r = x + w / 2
        top = z + h
        self.cut(l, r, z, top)
        for a, b in [(l, r), (r, l)]:
            (
                self.face(
                    "Reveal", (a, z, 0), (a, z, -0.124), (a, top, -0.124), (a, top, 0)
                )
                if a == l
                else self.face(
                    "Reveal", (a, z, -0.124), (a, z, 0), (a, top, 0), (a, top, -0.124)
                )
            )
        self.face(
            "Reveal", (l, top, 0), (l, top, -0.124), (r, top, -0.124), (r, top, 0)
        )
        self.light(l, r, z, top)
        self.bar("Silver", l - 0.04, r + 0.04, z - 0.047, z + 0.017, 0.096, -0.127)

    def screen(self, l, r, b, h, n, rows=1, door=None, d=-0.13):
        self.cut(l, r, b, h)
        self.flat("Glass", l, r, b, h, d)
        stations = np.linspace(l + 0.04, r - 0.04, n + 1)
        if door is not None:
            center = stations[door]
            stations = [x for x in stations if abs(x - center) > 1.1]
            self.bar("Silver", center - 0.036, center + 0.036, b + 2.4, h, 0.032, d)
        for x in stations:
            self.bar(
                "Silver", x - 0.04, x + 0.04, b, h, max(0.018, d + 0.07), d - 0.004
            )
        for z in np.linspace(b + 0.04, h - 0.04, rows + 1):
            self.bar("Silver", l, r, z - 0.04, z + 0.04, max(0.012, d + 0.058), d)
            if b + 0.1 < z < h - 0.1:
                self.flat("Spandrel", l, r, z - 0.24, z + 0.18, d + 0.009)
        if rows == 1 and h - b > 2.55:
            self.bar("Silver", l, r, b + 2.32, b + 2.4, 0.047, d)
            self.flat("Pale", l, r, b + 2.41, h - 0.08, d + 0.01)
        if door is not None:
            u = l + 0.04 + (r - l - 0.08) * door / n
            self.flat("Pale", u - 0.94, u + 0.94, b + 0.13, b + 2.19, d + 0.012)
            for x in [u - 0.99, u, u + 0.99]:
                self.bar("Silver", x - 0.055, x + 0.055, b, b + 2.34, 0.12, d)
            for z in [b + 0.06, b + 2.25]:
                self.bar("Silver", u - 1, u + 1, z - 0.06, z + 0.06, 0.117, d)
            for x in [u - 0.15, u + 0.15]:
                self.bar(
                    "Cap", x - 0.021, x + 0.021, b + 0.81, b + 1.42, 0.209, 0.174, True
                )
                for z in [b + 0.85, b + 1.36]:
                    self.bar("Silver", x - 0.019, x + 0.019, z, z + 0.035, 0.176, d)

    def bay(self, x, count):
        l = x - 1.36
        r = x + 1.36
        self.cut(l, r, 40.96, 40.96 + count * 3.25)
        for i in range(count):
            z = 40.96 + i * 3.25
            self.bar("Spandrel", l, r, z, z + 0.71, 0.756, -0.016, True)
            self.light(l, r, z + 0.71, z + 3.25, 0.75)
            for a, sign in [(l, -1), (r, 1)]:
                w = Wall(
                    self.p + self.t * a + self.n * (0.75 if sign > 0 else 0),
                    self.p + self.t * a + self.n * (0 if sign > 0 else 0.75),
                    self.group,
                )
                w.light(0, 0.75, z + 0.71, z + 3.25, 0, False)
            self.bar(
                "Silver", l - 0.1, r + 0.1, z - 0.016, z + 0.066, 0.867, -0.017, True
            )
        z += 3.25
        self.bar("Silver", l - 0.12, r + 0.12, z - 0.04, z + 0.075, 0.9, -0.03, True)


def row(w, l, r, z, pitch=3.03, h=1.8, offset=0):
    if r - l < 1.62:
        return
    count = max(1, round((r - l) / pitch))
    step = (r - l) / count
    for j in range(count):
        wide = (j + offset) % 5 == 2
        w.window(l + (j + 0.5) * step, min(step - 0.44, 2.13 if wide else 1.26), z, h)


def wall(p, q, k, base, interior=False):
    w = Wall(p, q, ["West", "Joyce", "Upper"][k])
    L = w.L
    x, y = (np.array(p) + q) / 2
    z = levels[k]
    nx, ny = w.n
    if interior:
        w.fill("Brick", 0, L, base, z)
        return
    west = x < 87 and nx < -0.9
    court = x < 101 and nx > 0.9
    street = ny < -0.9 and y < 0
    garden = (west or court) and y < 40
    portal = base > 40 and base < 42
    corner = street and x < 100
    north = ny < -0.9 and y > 38 and x > 112
    warm = street and 150 < x < 161
    # Different elevation schedules, measured from street-frame stations.
    if portal and garden:
        b = 41.7
        top = 47.15
        for center, width in zip(
            [30.15, 31.19, 32.06, 33.04, 34.16, 35.15, 36.0, 36.82],
            [0.81, 0.45, 0.45, 0.85, 0.85, 0.45, 0.45, 0.52],
        ):
            u = (center - p[1]) / w.t[1]
            if 0 < u < L:
                width = min(width, 2 * min(u, L - u) - 0.035)
                w.cut(u - width / 2, u + width / 2, b, top)
                for i in range(2):
                    w.light(
                        u - width / 2,
                        u + width / 2,
                        b + i * 2.725,
                        b + (i + 1) * 2.725,
                        -0.012,
                        width > 0.6,
                    )
                for a in (u - width / 2, u + width / 2 - 0.04):
                    w.bar("Silver", a, a + 0.04, b, top, 0.038, -0.016)
                w.bar(
                    "Silver", u - width / 2, u + width / 2, 44.38, 44.46, 0.04, -0.017
                )
    elif portal:
        w.screen(0.04, L - 0.04, 41.65, 54.38, 6, 4, d=-0.48)
        for t in range(5):
            a = 41.62 + t * 3.18
            w.bar("Silver", 0, L, a, a + 0.094, 0.46, -0.5, True)
    elif corner:
        w.screen(0.45, 16.62, 41.21, 47.77, 10, 2, d=-0.29)
        for a in [0.04, 16.62]:
            w.bar("Copper", a, a + 0.41, 41.21, 47.77, 1.19, -0.016, True)
        for b, t in [(40.53, 41.21), (47.77, 48.515)]:
            w.bar("Copper", 0.04, 17.03, b, t, 1.19, -0.016, True)
        for j in range(1, 10):
            a = 0.45 + j * 1.617
            w.bar("Silver", a - 0.024, a + 0.024, 41.23, 42.1, 1.13, 1.08, True)
        w.bar("Cap", 0.45, 16.62, 42.08, 42.13, 1.14, 1.07, True)
        row(w, 17.1, L, 41.85)
        row(w, 17.1, L, 45.1)
        for a in [48.6, 51.85]:
            row(w, 0, L, a)
        row(w, 0, L, 37.69, 2.85, 2.66)
    else:
        bays = []
        if street and 106 < x < 151:
            bays = [
                (u - p[0]) / w.t[0] for u in (114.9, 129.45, 144.0) if p[0] < u < q[0]
            ]
        if north and L > 40:
            bays = [(u - p[0]) / w.t[0] for u in (127.7, 142.4)]
        for u in bays:
            w.bay(u, [2, 4, 6][k])
        if L > 1.6:
            for i in range([2, 4, 6][k]):
                if garden and i < 2 and L > 8:
                    # G2 exterior vs G4 courtyard. Alternate first and second floor centers.
                    seq = (
                        (
                            [
                                1.9,
                                4.82,
                                7.86,
                                10.48,
                                13.15,
                                15.92,
                                18.43,
                                21.3,
                                23.85,
                                27.52,
                                29.07,
                                39.7,
                                41.9,
                                45.1,
                                48.5,
                                51.2,
                            ]
                            if i
                            else [
                                1.55,
                                4.76,
                                7.5,
                                10.68,
                                13.12,
                                16.04,
                                18.78,
                                21.6,
                                24.31,
                                27.02,
                                39.6,
                                43,
                                46.6,
                                49.5,
                                52.65,
                            ]
                        )
                        if west
                        else (
                            [11.28, 13.55, 17.15, 20.2, 22.24, 25.6, 28.15]
                            if i
                            else [10.97, 14.16, 16.59, 19.74, 22.66, 24.69, 27.75]
                        )
                    )
                    if west and y < 10:
                        seq = [-3.9, -1.2] + seq
                    for j, v in enumerate(seq):
                        u = (v - p[1]) / w.t[1]
                        width = 2.02 if j in (2, 6, 13) else 1.11
                        if width / 2 + 0.06 < u < L - width / 2 - 0.06:
                            w.window(u, width, 42.02 + 3.24 * i, 1.65)
                else:
                    for l, r in zip(
                        [0] + [a + 1.52 for a in bays], [a - 1.52 for a in bays] + [L]
                    ):
                        row(w, l, r, 41.87 + 3.25 * i, 3.02, 1.78, 1 if north else 0)
            if garden and L > 8 and y > 10 and y < 30:
                w.screen(
                    0.12,
                    L - 0.12,
                    36.477 if court else 36.59,
                    40.47,
                    round(L / 1.38),
                    door=4 if court else 6,
                )
            elif west and 37 < y < 44 and L > 1.9:
                w.screen(
                    0.035,
                    L - 0.035,
                    36.51,
                    40.46,
                    4 if L > 4 else 2,
                    door=2 if L > 4 else None,
                )
            elif court and 37 < y < 40:
                w.screen(0.05, L - 0.05, 36.5, 40.45, 2)
            elif ny > 0.9 and 9 < y < 11 and 160 < x < 168:
                # Project beyond the original site's narrow paving seam at V=9.95.
                w.cut(0.12, L - 0.12, 37.117, 40.68)
                face = Wall(p + w.n * .47, q + w.n * .47, "Access")
                face.screen(.12, L - .12, 37.117, 40.68, 6, door=4)
                for u in (.04, L-.12):
                    w.bar("Silver", u, u+.08, 36.98, 40.72, .50, -.015, True)
                w.bar("Cap", .04, L-.04, 40.68, 40.76, .53, -.01, True)
                w.bar("Stone", .12, L-.12, 36.90, 37.115, .365, -.01, True)
            elif not (west and 23 < y < 30):
                row(
                    w,
                    0,
                    L,
                    37.82 if x > 103 else 37.02,
                    2.97,
                    2.49 if x > 103 else 3.18,
                )
    if base < 40:
        w.fill("Warm" if warm else "Stone", 0, L, base, 40.53)
        w.fill(
            "Copper" if k == 0 or garden or corner else "Brick",
            0,
            L,
            40.53,
            min(z, 48.515),
        )
        if z > 48.515:
            w.fill("Brick", 0, L, 48.515, z)
    else:
        w.fill("Copper" if garden else "Brick", 0, L, base, z)


def build():
    for k, (part, h) in enumerate(zip(parts, levels)):
        for g in sh.get_parts(part):
            ring = list(orient(g).exterior.coords)
            for p, q in zip(ring, ring[1:]):
                p, q = np.array(p), np.array(q)
                mid = (p + q) / 2
                if P.boundary.distance(sh.Point(mid)) > 0.00001:
                    if k == 2:
                        wall(p, q, k, levels[1], True)
                    if k == 1 and mid[0] < 105:
                        wall(p, q, k, levels[0], True)
                    continue
                for cut, head in cuts:
                    if cut.intersects(sh.LineString([p, q])):
                        axis = 1 if head == 40.53 else 0
                        ts = [0, 1] + [
                            (u - p[axis]) / (q[axis] - p[axis])
                            for u in cut.bounds[axis::2]
                            if min(p[axis], q[axis]) < u < max(p[axis], q[axis])
                        ]
                        ts.sort()
                        for a, b in zip(ts, ts[1:]):
                            wall(
                                p + (q - p) * a,
                                p + (q - p) * b,
                                k,
                                (
                                    head
                                    if cut.contains(sh.Point(p + (q - p) * (a + b) / 2))
                                    else 35
                                ),
                            )
                        break
                else:
                    wall(p, q, k, 35)
            plane("Deck", "Roof", g, h)
            rim = g - g.buffer(-0.235, join_style=2)
            plane("Coping", "Cap", rim, h + 0.235)
            for r in [orient(rim).exterior, *orient(rim).interiors]:
                for p, q in zip(r.coords, list(r.coords)[1:]):
                    w = Wall(p, q, "Coping")
                    w.flat("Cap", 0, w.L, h, h + 0.235, 0)
    for j, (cut, h) in enumerate(cuts):
        area = P & cut
        plane("Passages", "Wood", area, h, False)
        ring = list(orient(area).exterior.coords)
        for p, q in zip(ring, ring[1:]):
            if P.boundary.distance(sh.Point((np.array(p) + q) / 2)) < 1e-5:
                continue
            w = Wall(q, p, "Passages")
            if j or w.n[1] > 0.5:
                w.screen(
                    0.35,
                    w.L - 0.35,
                    (37.37 if w.p[0] < 155 else 37.415) if j else 36.53,
                    h - 0.06,
                    10,
                    door=5 if j else None,
                )
            w.fill("Warm" if j else "Stone", 0, w.L, 35, h)
        for i in range(1, 36):
            w = (
                Wall((151.5, -5.53), (160.05, -5.53), "Passages")
                if j
                else Wall((86.4, 37.2), (86.4, 29.6), "Passages")
            )
            t = i * (15.23 if j else 11.49) / 36
            w.bar("Warm", 0, w.L, h - 0.05, h + 0.01, -t, -t - 0.055, True)
            if i in (5, 14, 23, 32):
                for a in [1.53, w.L - 1.53]:
                    w.bar(
                        "Light",
                        a - 0.1,
                        a + 0.1,
                        h - 0.069,
                        h - 0.045,
                        -t + 0.07,
                        -t - 0.12,
                        True,
                    )


def equipment():
    # Simplified contiguous envelopes of raised patches. No inferred plant internals.
    for x, y, u, v, h, k in [
        (122, 0, 130, 3, 58.28, 1),
        (172, 7, 176, 17, 65.18, 2),
        (158, 43, 170, 46, 64.03, 2),
        (170, 48, 173, 52, 64.30, 2),
        (155, 48, 160, 49, 63.25, 2),
        (119, 0, 121.97, 4, 56.04, 1),
        (176.12, 4, 180, 6, 62.76, 2),
        (174, 19, 180, 22, 62.45, 2),
    ]:
        w = Wall((x, y), (u, y), "RoofPlant")
        w.bar("Cap", 0, u - x, levels[k] - 0.02, h - 0.09, 0, y - v, True)
        w.bar("Silver", -0.04, u - x + 0.04, h - 0.09, h, 0.045, y - v - 0.045, True)
        for i in np.arange(1, u - x, 0.95):
            w.bar("Reveal", i, i + 0.024, levels[k] + 0.1, h - 0.09, 0.01, -0.012)


build()
equipment()
write()
