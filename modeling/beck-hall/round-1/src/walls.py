"""Independent face schedules, in outside-view order. See FACES.md."""

from mesh import *
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely import affinity

rng = np.random.default_rng(4145)


def ring(w, m, x, X, z, Z, d, t):
    flat(w, m, x, x + t, z, Z, d)
    flat(w, m, X - t, X, z, Z, d)
    flat(w, m, x + t, X - t, z, z + t, d)
    flat(w, m, x + t, X - t, Z - t, Z, d)


def frame(w, x, X, z, Z, d):
    ring(w, "Frame", x, X, z, Z, d, 0.045)
    reveal(w, "Cap", x + 0.045, X - 0.045, z + 0.045, Z - 0.045, d, d - 0.054)
    ring(w, "Joint", x + 0.045, X - 0.045, z + 0.045, Z - 0.045, d - 0.054, 0.017)
    flat(
        w,
        rng.choice(["Glass", "BlueGlass", "Frit"]),
        x + 0.062,
        X - 0.062,
        z + 0.062,
        Z - 0.062,
        d - 0.06,
    )


def panels(w, h):
    # P12 / P13. Apparent run of ~29 across F014, every second joint vented.
    group("FieldPanels")
    flat(w, "Grout", 0, w.l, 32.27, h, -0.45)
    n = 29
    pitch = w.l / n
    dz = 3.77
    flat(w, "Panel", 0, w.l, 32.27, h - 11.79)
    flat(w, "Panel", 0, w.l, h - 0.46, h)
    for i in range(n):
        x = i * pitch + 0.009
        X = x + pitch - 0.018
        for j in range(3):
            top = h - 0.472 - j * dz
            bot = top - dz + 0.018
            l = x + 0.247
            r = X - 0.247
            b = bot + 0.825
            t = top - 0.475
            flat(w, "Panel", x, l, bot, top)
            flat(w, "Panel", r, X, bot, top)
            flat(w, "Panel", l, r, bot, b)
            flat(w, "Panel", l, r, t, top)
            reveal(w, "Grout", x, X, bot, top, 0, -0.051)
            # Cast reveals splay into the panel. Dark line around a recessed silver frame.
            reveal(w, "Panel", l, r, b, t, 0, -0.17, 0.109)
            reveal(
                w, "Grout", l + 0.109, r - 0.109, b + 0.109, t - 0.109, -0.17, -0.251
            )
            frame(w, l + 0.109, r - 0.109, b + 0.109, t - 0.109, -0.251)
            bar(w, "Stone", l + 0.10, r - 0.10, b + 0.077, b + 0.122, -0.128, -0.26)
            if rng.uniform() < 0.94:
                left = l + 0.176
                right = r - 0.176
                z = b + 0.18
                Z = t - 0.18
                a = rng.choice([0.12, 0.44, 0.84, 0.96, 1, 1, 1, 1, 1])
                flat(w, "Shade", left, left + (right - left) * a, z, Z, -0.302)
                for u in np.arange(left + 0.036, left + (right - left) * a, 0.057):
                    flat(w, "Stone", u - 0.006, u + 0.005, z, Z, -0.297)
            if j < 2 and i % 2 == 0:
                c = (x + X) / 2
                bar(
                    w,
                    "Joint",
                    c - 0.186,
                    c + 0.186,
                    bot - 0.097,
                    bot + 0.018,
                    0.013,
                    -0.08,
                )
                for z in [bot - 0.076, bot - 0.047, bot - 0.018]:
                    flat(w, "Cap", c - 0.17, c + 0.17, z, z + 0.008, 0.018)
        flat(w, "Grout", x - 0.009, x + 0.009, h - 0.46, h, 0.001)
    for j in range(4):
        z = h - 0.463 - j * dz
        flat(w, "Grout", 0, w.l, z - 0.009, z + 0.009, -0.01)


def slots():
    # P02, P03 and P10. Fixed stations over the four almost-collinear segments.
    # Openings adapt to each original edge, so its corners are preserved.
    for i in range(2, 7):
        w = edge(i)
        group("LawnSlots")
        prev = 0
        for station in np.linspace(58.84, 15.37, 8):
            mid = (station - w.p[0]) / w.x[0]
            if mid < 0 or mid > w.l:
                continue
            l = mid - 0.694
            r = mid + 0.694
            assert prev < l and r < w.l, (i, mid)
            flat(w, "Brick", prev, l, 32.27, SE)
            prev = r
            low = [34.77, 34.94, 35.14, 35.32, 35.57, 35.92, 36.09, 36.39][
                round((58.84 - station) / 6.21)
            ]
            flat(w, "Brick", l, r, 32.27, low)
            reveal(w, "Brick", l, r, low, SE, 0, -0.475)
            flat(w, "Shadow", l, r, low, SE, -0.475)
            for j in range(3):
                h = SE - 1.26 - j * 3.77
                z = max(h - 2.46, low + 0.049)
                if h - z < 0.16:
                    continue
                frame(w, l + 0.018, r - 0.018, z, h, -0.388)
                bar(w, "Frame", mid - 0.026, mid + 0.026, z, h, -0.341, -0.45)
                if h - z > 1:
                    bar(w, "Iron", l + 0.03, r - 0.03, z + 0.26, z + 0.31, -0.36, -0.44)
                    if (i + j) % 3 == 0:
                        flat(
                            w,
                            "Shade",
                            mid + 0.04,
                            r - 0.09,
                            h - 0.69,
                            h - 0.083,
                            -0.436,
                        )
                        flat(
                            w, "Frame", mid + 0.04, r - 0.09, h - 0.71, h - 0.69, -0.43
                        )
                bar(w, "Cap", l + 0.018, r - 0.018, z + 0.039, z + 0.084, -0.314, -0.41)
                if j > 0:
                    bar(
                        w,
                        "Panel",
                        l + 0.028,
                        r - 0.028,
                        h + 0.015,
                        h + 1.29,
                        -0.099,
                        -0.44,
                    )
                    bar(
                        w,
                        "Lintel",
                        l + 0.02,
                        r - 0.02,
                        h + 1.124,
                        h + 1.16,
                        -0.089,
                        -0.139,
                    )
                    flat(w, "Joint", l + 0.018, r - 0.018, h, h + 0.015, -0.22)
            bar(w, "Panel", l - 0.035, r + 0.035, SE - 1.27, SE + 0.093, 0.381, -0.449)
            bar(w, "Grout", l - 0.04, r + 0.04, SE - 0.31, SE - 0.27, 0.389, 0.36)
            bar(w, "Cap", l - 0.052, r + 0.052, SE + 0.093, SE + 0.154, 0.409, -0.449)
            bar(w, "Stone", l, r, low - 0.07, low + 0.048, 0.044, -0.477)
        flat(w, "Brick", prev, w.l, 32.27, SE)


def leaf(w, a, b, z, entry, j):
    m = "White" if entry else "Frame"
    d = -0.149
    flat(w, "Liner", a, b, z, z + 2.18, -0.74)
    bar(w, "Cap", a, b, z + 0.03, z + 0.109, -0.61, -0.733)
    reveal(w, "Shadow", a, b, z, z + 2.18, d - 0.05, -0.74)
    ring(w, m, a, b, z + 0.014, z + 2.174, d, 0.089)
    bar(w, m, a, b, z + 0.013, z + 0.185, d + 0.004, d - 0.049)
    # P06 only supplies a possible narrow secondary leaf treatment.
    if entry:
        bar(w, m, a, b, z + 0.884, z + 1.122, d + 0.004, d - 0.05)
    for t, T in (
        [(z + 0.185, z + 0.884), (z + 1.122, z + 2.085)]
        if entry
        else [(z + 0.185, z + 2.085)]
    ):
        reveal(w, "Frame", a + 0.089, b - 0.089, t, T, d, d - 0.052)
        ring(w, "Iron", a + 0.089, b - 0.089, t, T, d - 0.047, 0.013)
        flat(w, "DoorPane", a + 0.102, b - 0.102, t + 0.013, T - 0.013, d - 0.052)
    u = a + 0.052 if j % 2 else b - 0.052
    for h in [z + 0.87, z + 1.13]:
        bar(w, "Pull", u - 0.019, u + 0.019, h, h + 0.034, -0.06, d)
    bar(w, "Iron", u - 0.029, u + 0.029, z + 0.85, z + 1.183, -0.113, -0.154)
    bar(w, "Pull", u - 0.016, u + 0.016, z + 0.85, z + 1.183, -0.034, -0.068)
    bar(w, "Iron", u - 0.013, u + 0.013, z + 1.232, z + 1.267, d + 0.005, d)
    for h in [0.28, 1.32, 1.93]:
        s = a if j % 2 == 0 else b - 0.025
        bar(w, "Cap", s, s + 0.025, z + h, z + h + 0.114, d + 0.011, d - 0.035)
    bar(w, "Cap", a + 0.04, b - 0.04, z + 0.95, z + 1.025, -0.26, -0.31)


def entry(key):
    i, l, r, z, a, b, D = entries[key]
    w = edge(i)
    ne = i == 0
    group("ForkBank" if ne else "NotchTrial")
    x = w.l - 8.35 / abs(w.x[0]) if ne else 0
    X = w.l
    bot = 32.27
    H = LINK if ne else SE
    top = z + 2.58 if ne else z + 2.32
    flat(w, "Brick", x, a, bot, H)
    flat(w, "Brick", b, X, bot, H)
    flat(w, "Brick", a, b, top, H)
    flat(w, "Skirt", a, b, bot, z)
    reveal(w, "Iron", a, b, z, top, 0, -0.15)
    for A, B in [(a, l), (r, b)]:
        if B - A < 0.14:
            bar(w, "Iron", A, B, z, top, -0.023, -0.226)
            continue
        for j in range(2 if ne else 1):
            s = A + j * (B - A) / 2
            t = s + (B - A) / 2
            frame(w, s, t, z, z + 2.215, -0.112)
            bar(w, "Cap", s, t, z, z + 0.107, -0.054, -0.14)
            frame(w, s, t, z + 2.215, top, -0.09)
    n = 6 if ne else 2
    pitch = (r - l) / n
    for j in range(n):
        leaf(w, l + pitch * j + 0.004, l + pitch * (j + 1) - 0.004, z, ne, j)
    bar(w, "Iron", l, r, z + 2.175, z + 2.213, -0.019, -0.17)
    for j in range(n // 2):
        s = l + 2 * j * pitch
        if ne:
            frame(w, s, s + 2 * pitch, z + 2.213, top, -0.077)
        else:
            bar(w, "Frame", s, s + 2 * pitch, z + 2.213, top, 0, -0.16)
    for j in range(n // 2 + 1):
        s = l + 2 * j * pitch
        bar(w, "Frame", s - 0.025, s + 0.025, z, z + 2.215, -0.085, -0.154)
    bar(w, "Pull", l, r, z, z + 0.013, 0.027, -0.19)
    if ne:
        group("Fascia")
        bar(w, "Panel", 1.056, 9.35, 40.52, 41.10, 1.54, -0.18)
        bar(w, "Grout", 1.04, 9.351, 41.1, 41.143, 1.559, -0.19)
        bar(w, "Shadow", 1.078, 9.343, 40.493, 40.52, 1.47, -0.06)
        bar(w, "Cap", 1.081, 9.344, 40.444, 40.493, 1.468, 1.417)
        bar(w, "Iron", 1.14, 9.304, 40.45, 40.50, -0.035, -0.19)
        for u in np.linspace(1.056, 9.35, 6)[1:-1]:
            flat(w, "Grout", u - 0.009, u + 0.009, 40.52, 41.10, 1.542)
            bar(w, "Cap", u - 0.012, u + 0.012, 40.484, 40.494, 1.47, 0.006)
        flat(w, "Grout", 1.056, 9.35, 40.86, 40.876, 1.543)


def facade(w, i, key, h):
    if i in range(2, 7):
        return
    if i == 0 and key == "R03":
        entry("NE")
        return
    if i == 9:
        entry("SE")
        return
    if i == 14:
        panels(w, h)
        return
    # Removable unknown elevations use envelope infill only.
    group(
        "SurveyHold%03d" % i
        if i in (7, 8, 10, 11, 12, 13, 15, 17, 18, 19, 20, 21)
        else "BrickEnds"
    )
    flat(w, "Brick", 0, w.l, 32.27, h)
    if i in [19, 16]:
        group("Name%03d" % i)
        label(
            w,
            "BECK",
            2.02 if i == 19 else 2.32,
            42.66 if i == 19 else 41.62,
            1.115,
            0.303,
            "White",
            0.055,
            -0.003,
        )
    if i == 20:
        # Small address blade on the return at the right of the bank in P04. Test on the face looking toward the fork.
        group("Address")
        bar(w, "Frit", 0.16, 0.875, 40.10, 40.72, 0.037, -0.006)
        flat(w, "Sign", 0.16, 0.875, 40.63, 40.72, 0.04)
        label(w, "99", 0.31, 40.476, 0.218, 0.158, "White", 0.045, 0.04)
        label(w, "Beck Hall", 0.487, 40.226, 0.535, 0.091, "White", 0.045, 0.04)


class Pen(BasePen):
    def _moveTo(self, p):
        self.ps = [p]

    def _lineTo(self, p):
        self.ps.append(p)

    def _qCurveToOne(self, q, r):
        p = self.ps[-1]
        for t in (0.25, 0.5, 0.75, 1):
            self.ps.append(
                [
                    (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c
                    for a, b, c in zip(p, q, r)
                ]
            )

    def _closePath(self):
        if len(self.ps) > 2:
            self.g = self.g.symmetric_difference(Polygon(self.ps).buffer(0))


def label(w, text, x, z, W, H, m, d, b):
    font = TTFont("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    glyphs = font.getGlyphSet()
    off = 0
    parts = []
    for ch in text:
        gl = glyphs[font.getBestCmap()[ord(ch)]]
        pen = Pen(glyphs)
        pen.g = Polygon()
        gl.draw(pen)
        if not pen.g.is_empty:
            parts.append(affinity.translate(pen.g, off))
        off += gl.width + 69
    shape = sh.union_all(parts)
    a, c, A, C = shape.bounds
    shape = affinity.scale(
        affinity.translate(shape, -0.5 * (a + A), -0.5 * (c + C)),
        W / (A - a),
        H / (C - c),
        origin=(0, 0),
    )
    for p in sh.get_parts(sh.orient_polygons(shape.simplify(0.0011))):
        for t in sh.get_parts(sh.constrained_delaunay_triangles(p)):
            face(
                m,
                *[
                    w.pt(x + u, z + v, d)
                    for u, v in list(sh.orient_polygons(t).exterior.coords)[:-1]
                ]
            )
        for line in [p.exterior, *p.interiors]:
            for (u, h), (U, H) in zip(line.coords, line.coords[1:]):
                face(
                    "Cap",
                    w.pt(x + u, z + h, b),
                    w.pt(x + U, z + H, b),
                    w.pt(x + U, z + H, d),
                    w.pt(x + u, z + h, d),
                )


def extras():
    slots()
    # Measured narrow high clusters. Omit unidentified small roof clutter.
    group("RoofProfiles")
    for x, y, X, Y, base in [
        (-18.1, -0.4, -16.23, 3.7, NW),
        (22.5, 1.59, 23.5, 2.5, SE),
        (35.5, 1.59, 36.5, 2.5, SE),
        (47.5, 1.59, 48.5, 2.5, SE),
        (36.6, -11.44, 38.34, -10.61, SE),
    ]:
        q = roof[
            (roof[:, 0] > x - 0.35)
            & (roof[:, 0] < X + 0.35)
            & (roof[:, 1] > y - 0.35)
            & (roof[:, 1] < Y + 0.35)
        ]
        high = q[q[:, 2] > base + 0.5, 2]
        if len(high) < 2:
            continue
        h = float(np.median(high))
        print("roof cluster", x, y, len(high), round(h, 3))
        box3("Cap", x - 0.09, y - 0.09, base, X + 0.09, Y + 0.09, base + 0.16)
        box3("Lintel", x, y, base + 0.16, X, Y, h - 0.086)
        box3("Frame", x - 0.045, y - 0.045, h - 0.086, X + 0.045, Y + 0.045, h)
    # P13 and R04 constrain only the visible silhouette of the screened projection.
    group("R04")
    box3("Cap", 11.5, -12, SE, 14.5, -6.12, SE + 0.28)
    box3("Lintel", 11.69, -11.88, SE + 0.28, 14.29, -6.25, 49.72)
    box3("Frame", 11.58, -11.97, 49.72, 14.41, -6.19, 49.87)
    for w in [
        Axis(np.array(a), np.array(b))
        for a, b in zip(
            [(11.5, -12), (14.5, -12), (14.5, -6.12), (11.5, -6.12)],
            [(14.5, -12), (14.5, -6.12), (11.5, -6.12), (11.5, -12)],
        )
    ]:
        for i in np.linspace(0.025, w.l - 0.025, round(w.l / 1.4) + 1):
            bar(w, "Iron", i - 0.024, i + 0.024, SE + 0.18, 50.49, 0.015, -0.043)
        for z in [49.85, 50.1, 50.44]:
            bar(w, "Iron", 0, w.l, z, z + 0.05, 0.024, -0.049)
        recess = -0.105 if w.l < 4 else -0.168
        for s in np.arange(46.6, 49.6, 0.185):
            bar(w, "Grout", 0.2, w.l - 0.2, s, s + 0.055, recess, recess - 0.11)
