"""Parametric facade study. Distances and station heights in metres."""

from export import *
import random
import garden as detail

rng = random.Random(4179)


def consume_light(vent):
    rng.random()
    if rng.random()<.45 and vent:
        rng.random()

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
        self.replace_west = False

    def pt(self, u, z, d):
        return xyz(*(self.p + self.t * u + self.n * d), z)

    def face(self, m, *pts):
        a, b = (14.75, 7.0456) if m == "Copper" else (3.12, 3.2)
        if m=="Pier": a,b=4.32,4.32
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

    def light(self, l, r, b, h, d=-0.121, vent=True, bay=False):
        # dark rubber surround, glazing, applied aluminum profiles and vent rail
        self.flat("Reveal", l, r, b, h, d)
        m = rng.choices(["Glass", "Pale", "Shade"], [6, 3, 1])[0]
        self.flat(m, l + 0.071, r - 0.071, b + 0.072, h - 0.071, d + 0.008)
        draw = rng.random() < 0.45 and vent
        if draw:
            drop = rng.uniform(0.21, 0.82)
        if bay:
            split = (l + r) / 2
            for a, c in [(l + 0.071, split - 0.046), (split + 0.046, r - 0.071)]:
                self.flat("Glass", a, c, b + 0.07, h - 0.07, d + 0.012)
            if vent:
                # Paired lights have independent shades and a clear operable vent.
                for a, c, depth in [
                    (l + 0.074, split - 0.049, 0.94 if draw else 0.36),
                    (split + 0.049, r - 0.074, 1.81 if draw else 0),
                ]:
                    if not depth:
                        continue
                    stop = h - 0.076 - depth
                    self.flat("Shade", a, c, stop, h - 0.076, d + 0.016)
                    for z in np.arange(stop + 0.014, h - 0.086, 0.046):
                        self.face(
                            "Blind",
                            (a, z - 0.012, d + 0.036),
                            (c, z - 0.012, d + 0.036),
                            (c, z + 0.014, d + 0.018),
                            (a, z + 0.014, d + 0.018),
                        )
                    self.bar(
                        "Satin", a, c, stop - 0.008, stop + 0.016, d + 0.04, d + 0.014
                    )
            for x in (l, r - 0.054):
                self.bar("Satin", x, x + 0.054, b, h, d + 0.082, d - 0.004)
            for z in (b, h - 0.054):
                self.bar(
                    "Satin", l + 0.054, r - 0.054, z, z + 0.054, d + 0.078, d - 0.005
                )
            if vent:
                self.bar(
                    "Gasket",
                    split - 0.045,
                    split + 0.045,
                    b + 0.054,
                    h - 0.054,
                    d + 0.043,
                    d + 0.008,
                )
                self.bar(
                    "Satin",
                    split - 0.029,
                    split + 0.029,
                    b + 0.054,
                    h - 0.054,
                    d + 0.088,
                    d + 0.042,
                )
                self.bar(
                    "Gasket",
                    l + 0.054,
                    split - 0.045,
                    b + 0.312,
                    b + 0.411,
                    d + 0.043,
                    d + 0.008,
                )
                self.bar(
                    "Satin",
                    l + 0.054,
                    split - 0.045,
                    b + 0.33,
                    b + 0.393,
                    d + 0.08,
                    d + 0.04,
                )
            return
        if draw:
            end = h - drop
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
        if self.replace_west and z < 48:
            # Keep the R2 random stream for all unrelated blind positions.
            consume_light(True)
            return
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

    def entrance(self, u, b):
        from fit import names, surface

        # A level painted bottom rail rests on a profiled metal shoe.
        # Keep the load-bearing front on one paving patch, past the Court seam.
        name = names[b].replace(" ", "")
        old = self.group
        self.group = "Door_" + name
        x = u - 1.045
        y = u + 1.045
        h = b + 0.046
        front = 0.117
        back = 0.070
        self.bar("Reveal", x, y, b - 0.096, h - 0.002, 0.069, -0.135, True)
        # Downturned face, outer jamb feet and two returns. Reverse back face.
        self.group = "Shoe_" + name
        for l, r, d, e, count in [
            (x, y, front, front, 105),
            (y, y, front, back, 4),
            (x, x, back, front, 4),
            (y, x, back, back, 105),
        ]:
            us = np.linspace(l, r, count + 1)
            # Access crosses a 19mm joint strip, 7mm above the paving. Scribe
            # both edges at their actual U, leaving a 0.04mm horizontal tolerance.
            if name == "Access" and count > 4:
                for U in (162.980006, 162.999004):
                    u0 = (U - self.p[0] - self.n[0] * d) / self.t[0]
                    us = np.sort(np.append(us, [u0 - 0.00004, u0 + 0.00004]))
                if l > r:
                    us = us[::-1]
                count = len(us) - 1
            ds = np.linspace(d, e, count + 1)
            base = (
                surface(self.p + us[:, None] * self.t + ds[:, None] * self.n) - 0.0004
            )
            assert np.isfinite(base).all() and max(base) < h
            for i in range(count):
                j = i + 1
                self.face(
                    "Satin",
                    (us[i], base[i], ds[i]),
                    (us[j], base[j], ds[j]),
                    (us[j], h, ds[j]),
                    (us[i], h, ds[i]),
                )
        self.face("Satin", (x, h, front), (y, h, front), (y, h, back), (x, h, back))
        self.group = "Door_" + name
        # Dark undercut, pale jambs and separate leaf profiles around recessed glass.
        self.bar("Reveal", x, y, h, b + 2.345, 0.078, -0.131, True)
        for a in [x, y - 0.078]:
            self.bar("Enamel", a, a + 0.078, h, b + 2.343, 0.132, 0.074)
            self.bar("Satin", a + 0.014, a + 0.064, h + 0.013, b + 2.32, 0.136, 0.128)
        self.bar("Enamel", x + 0.078, y - 0.078, b + 2.258, b + 2.342, 0.128, 0.074)
        for l, r in [(x + 0.087, u - 0.006), (u + 0.006, y - 0.087)]:
            self.bar("Enamel", l, r, h, b + 0.178, 0.116, 0.075)
            self.bar("Satin", l + 0.008, r - 0.008, h + 0.011, b + 0.119, 0.12, 0.11)
            for a in [l, r - 0.069]:
                self.bar("Enamel", a, a + 0.069, b + 0.178, b + 2.246, 0.114, 0.075)
            self.bar("Enamel", l + 0.069, r - 0.069, b + 2.171, b + 2.246, 0.114, 0.075)
            self.flat("Glass", l + 0.083, r - 0.083, b + 0.192, b + 2.157, 0.081)
            for a in (l + 0.069, r - 0.083):
                self.bar("Gasket", a, a + 0.014, b + 0.179, b + 2.17, 0.095, 0.076)
            for z in (b + 0.178, b + 2.157):
                self.bar("Gasket", l + 0.083, r - 0.083, z, z + 0.014, 0.094, 0.076)
        for s in (-1, 1):
            a = u + s * 0.134
            for z in (b + 0.87, b + 1.477):
                self.bar(
                    "Satin",
                    min(a, u + s * 0.044) - 0.014,
                    max(a, u + s * 0.044) + 0.014,
                    z,
                    z + 0.033,
                    0.214,
                    0.113,
                    True,
                )
            self.bar(
                "Enamel", a - 0.017, a + 0.017, b + 0.868, b + 1.513, 0.222, 0.192, True
            )
            self.bar("Satin", a - 0.011, a + 0.011, b + 0.878, b + 1.503, 0.224, 0.218)
        self.group = old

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
            if door is not None:
                self.bar(
                    "Satin", x - 0.023, x + 0.023, b + 0.095, h - 0.09, 0.035, 0.015
                )
                for a in (x - 0.052, x + 0.04):
                    self.bar("Gasket", a, a + 0.012, b + 0.09, h - 0.08, -0.025, d)
        for z in np.linspace(b + 0.04, h - 0.04, rows + 1):
            if door is not None and z < b + 0.1:
                for a, c in [(l, center - 1.045), (center + 1.045, r)]:
                    self.bar("Silver", a, c, b, b + 0.097, 0.014, d)
            else:
                self.bar("Silver", l, r, z - 0.04, z + 0.04, max(0.012, d + 0.058), d)
            if b + 0.1 < z < h - 0.1:
                self.flat("Spandrel", l, r, z - 0.24, z + 0.18, d + 0.009)
        if rows == 1 and h - b > 2.55:
            self.bar("Silver", l, r, b + 2.32, b + 2.4, 0.047, d)
            self.flat("Pale", l, r, b + 2.41, h - 0.08, d + 0.01)
        if door is not None:
            self.entrance(center, b)
            if b in (36.51,36.59):
                detail.entrance_cap(self,center,b)

    def bay(self, x, count):
        l = x - 1.36
        r = x + 1.36
        self.cut(l, r, 40.96, 40.96 + count * 3.25)
        for i in range(count):
            z = 40.96 + i * 3.25
            self.bar("Spandrel", l, r, z, z + 0.71, 0.756, -0.016, True)
            self.light(l, r, z + 0.71, z + 3.25, 0.686, bay=True)
            for a, sign in [(l, -1), (r, 1)]:
                w = Wall(
                    self.p + self.t * a + self.n * (0.75 if sign > 0 else 0),
                    self.p + self.t * a + self.n * (0 if sign > 0 else 0.75),
                    self.group,
                )
                w.light(0, 0.75, z + 0.71, z + 3.25, -0.061, False, bay=True)
            for a in [l - 0.026, r - 0.034]:
                self.bar(
                    "Satin",
                    a - 0.032,
                    a + 0.092,
                    z + 0.064,
                    z + 3.245,
                    0.789,
                    0.676,
                    True,
                )
            self.bar(
                "Satin", l - 0.028, r + 0.028, z + 0.659, z + 0.734, 0.786, 0.681, True
            )
            self.bar("Satin", x - 0.023, x + 0.023, z + 0.067, z + 0.66, 0.774, 0.749)
            for a in [l - 0.038, r - 0.012]:
                self.bar(
                    "Silver", a, a + 0.05, z + 0.663, z + 0.734, 0.73, -0.009, True
                )
            self.bar(
                "Gasket", l - 0.04, r + 0.04, z - 0.051, z - 0.012, 0.803, -0.015, True
            )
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
    # Upper-plan outer edges (Rutgers C PDF pp 4 and 6). Scale the scanned
    # centre marks between corners. Third-floor and ground variants stay estimates.
    outer_north = k == 2 and ny > 0.99 and y > 54 and L > 65
    outer_east = k == 2 and nx > 0.99 and x > 181 and y > 10 and L > 14
    # Different elevation schedules, measured from street-frame stations.
    w.replace_west=west and not portal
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
                for _ in range(2):
                    consume_light(width>.6)
        detail.tall(w)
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
                if (outer_north or outer_east) and i >= 2:
                    if outer_north:
                        # Upper north edge normalized between 89 and 1701 px.
                        marks = [
                            124,
                            274,
                            315,
                            472,
                            513,
                            595,
                            636,
                            718,
                            800,
                            842,
                            923,
                            964,
                            1054,
                            1121,
                            1204,
                            1251,
                            1332,
                            1373,
                            1454,
                            1495,
                            1667,
                        ]
                        wide = {124, 718, 1054, 1121, 1667}
                        stations = [(L * (1701 - a) / (1701 - 89), a) for a in marks]
                    else:
                        # Clockwise page edge. GIS return splits this run at V=39.3.
                        marks = [
                            62,
                            175,
                            217,
                            298,
                            340,
                            423,
                            506,
                            548,
                            629,
                            670,
                            754,
                            826,
                            868,
                            957,
                            998,
                        ]
                        wide = {62, 423, 754}
                        stations = [
                            ((54.8 - (a - 30) * 60.37 / 1384 - p[1]) / w.t[1], a)
                            for a in marks
                        ]
                    for u, a in stations:
                        width = 1.98 if a in wide else 1.16
                        if width / 2 + 0.04 < u < L - width / 2 - 0.04:
                            w.window(u, width, 41.87 + 3.25 * i, 1.78)
                elif garden and i < 2 and L > 8:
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
            if west and 24<y<30:
                detail.return_glass(w,.025,L-.025,36.51,40.47,2)
            elif garden and L > 8 and y > 10 and y < 30:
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
                face = Wall(p + w.n * 0.47, q + w.n * 0.47, "Access")
                face.screen(0.12, L - 0.12, 37.117, 40.68, 6, door=4)
                for u in (0.04, L - 0.12):
                    w.bar("Silver", u, u + 0.08, 36.98, 40.72, 0.50, -0.015, True)
                w.bar("Cap", 0.04, L - 0.04, 40.68, 40.76, 0.53, -0.01, True)
                w.bar("Stone", 0.12, L - 0.12, 36.90, 37.115, 0.365, -0.01, True)
            elif not (west and 23 < y < 30):
                row(
                    w,
                    0,
                    L,
                    37.82 if x > 103 else 37.02,
                    2.97,
                    2.49 if x > 103 else 3.18,
                )
    if w.replace_west:
        w.replace_west=False
        state=rng.getstate()
        detail.west_rows(w)
        if y>44:
            for v in (51.65,48.63):
                w.window((v-p[1])/w.t[1],1.16,36.94,3.45)
        elif y<10:
            for v,width in [(9.14,1.19),(7.02,1.19),(3.97,1.19),(1.35,1.19),(-2.1,2.08)]:
                w.window((v-p[1])/w.t[1],width,37.02,3.36)
        rng.setstate(state)
    if base < 40:
        if x<87 and 24<y<27 and abs(nx)<.1:
            detail.return_glass(w,.028,L-.028,36.51,40.47,1)
        w.fill("Pier" if x<87 else ("Warm" if warm else "Stone"),0,L,base,40.53)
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
            if not j:
                if w.n[1] < -.5:
                    # Glass enters from west and meets the solid pier before halfway.
                    detail.return_glass(w,.035,5.05,36.51,h-.06,4)
                else:
                    detail.return_glass(w,.035,w.L-.055,36.53,h-.06,10)
            if j:
                w.screen(
                    0.35,
                    w.L - 0.35,
                    (37.37 if w.p[0] < 155 else 37.415) if j else 36.53,
                    h - 0.06,
                    10,
                    door=5 if j else None,
                )
            w.fill("Warm" if j else "Pier", 0, w.L, 35, h)
        if not j:
            # Long narrow slats along the walking direction, same head clearance.
            w=Wall((86.39,29.6),(97.88,29.6),"Passages")
            for d in np.arange(.04,7.58,.112):
                w.bar("Wood",0,w.L,h-.05,h+.004,-d,-d-.087,True)
            for u in (1.35,4.22,7.09,9.96):
                for d in (1.54,6.06):
                    w.bar("Light",u-.092,u+.092,h-.069,h-.045,-d+.09,-d-.09,True)
            continue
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


detail.pier_maps()
build()
equipment()
write()
