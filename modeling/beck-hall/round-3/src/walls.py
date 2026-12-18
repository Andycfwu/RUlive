"""Independent face schedules, in outside-view order. See FACES.md."""

from mesh import *
from bank import canopy,lower
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely import affinity

# 0981–82 matched across the fixture and marked blind, outside from v15.
FIELD_COUNT = 30
VENT_BAYS = (2,4,6,8,10,12,14,16,18,20,22,24,26,28,30)
# Historical light/dark groupings guide openness only. No current occupancy implied.
OPEN = ({1,2,6,9,10,12,13,16,21,22,23,24,25,28,30},{3,18,23,26,28},set())
PART = ({11,14,15,19,20,27,29},{2,15,16,17,22,25,27,29},{1,6,8,10,18,21,22,25,27,28})
def ring(w, m, x, X, z, Z, d, t):
    flat(w, m, x, x + t, z, Z, d)
    flat(w, m, X - t, X, z, Z, d)
    flat(w, m, x + t, X - t, z, z + t, d)
    flat(w, m, x + t, X - t, Z - t, Z, d)


def frame(w, x, X, z, Z, d, pane="BlueGlass"):
    ring(w, "Frame", x, X, z, Z, d, 0.045)
    reveal(w, "Cap", x + 0.045, X - 0.045, z + 0.045, Z - 0.045, d, d - 0.054)
    ring(w, "Joint", x + 0.045, X - 0.045, z + 0.045, Z - 0.045, d - 0.054, 0.017)
    flat(
        w,
        pane,
        x + 0.062,
        X - 0.062,
        z + 0.062,
        Z - 0.062,
        d - 0.06,
    )


def panels(w, h):
    # Two horizontal lines of vents, phase counted from the clear right return.
    group("FieldPanels")
    flat(w, "Liner", 0, w.l, 32.27, h, -0.45)
    n = FIELD_COUNT
    pitch = w.l / n
    dz = 3.77
    flat(w, "Brick", 0, w.l, 32.27, h - 11.79)
    flat(w, "Panel", 0, w.l, h - 0.46, h)
    for i in range(n):
        x = i * pitch + 0.009
        group("FieldPanels")
        X = x + pitch - 0.018
        for j in range(3):
            group("FieldPanels")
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
            flat(w, "Grout", x-.009,x,bot,top,-.045)
            flat(w, "Grout", X,X+.009,bot,top,-.045)
            # Cast reveals splay into the panel. Dark line around a recessed silver frame.
            reveal(w, "Panel", l, r, b, t, 0, -0.17, 0.109)
            reveal(
                w, "Grout", l + 0.109, r - 0.109, b + 0.109, t - 0.109, -0.17, -0.251
            )
            frame(w, l + 0.109, r - 0.109, b + 0.109, t - 0.109, -0.251, "Vision")
            bar(w, "Stone", l + 0.10, r - 0.10, b + 0.077, b + 0.122, -0.128, -0.26)
            if i+1 not in OPEN[j]:
                group("FieldBlinds")
                left, right = l+.174, r-.174
                # Individual angled slats behind the pane, no solid duplicate face.
                fraction = .68 if i+1 in PART[j] else 1
                count = 12
                pitch_blind = (right-left)/count
                for k in range(round(count*fraction)):
                    u = left + k*pitch_blind
                    U = u + pitch_blind*.94
                    face("Shade",w.pt(u,b+.165,-.378),w.pt(U,b+.165,-.362),
                         w.pt(U,t-.165,-.362),w.pt(u,t-.165,-.378))
                    # Turned edge lets the vertical rhythm read at a grazing angle.
                    face("Stone",w.pt(U,b+.165,-.362),w.pt(U+.003,b+.165,-.375),
                         w.pt(U+.003,t-.165,-.375),w.pt(U,t-.165,-.362))
            if j < 2 and i+1 in VENT_BAYS:
                group("FieldVents")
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
        group("FieldPanels")
        flat(w, "Grout", x - 0.009, x + 0.009, h - 0.46, h, 0.001)
    group("FieldLight")
    bar(w,"Iron",6*pitch-.135,6*pitch+.135,h-.66,h-.44,.21,-.015)
    bar(w,"Cap",6*pitch-.225,6*pitch+.225,h-.57,h-.33,.41,.17)
    flat(w,"White",6*pitch-.19,6*pitch+.19,h-.54,h-.385,.415)
    group("FieldPanels")
    for j in range(4):
        z = h - 0.463 - j * dz
        flat(w, "Grout", 0, w.l, z - 0.009, z + 0.009, -0.01)


def slots():
    # P02, P03 and P10. Fixed stations over the five almost-collinear segments.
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
                frame(w, l + 0.018, r - 0.018, z, h, -0.388, "Vision")
                bar(w, "Frame", mid - 0.026, mid + 0.026, z, h, -0.341, -0.45)
                if h - z > 1:
                    bar(w, "Iron", l + 0.03, r - 0.03, z + 0.26, z + 0.31, -0.36, -0.44)
                    if j == 0 and station > 45:
                        flat(
                            w,
                            "Shade",
                            mid + 0.04,
                            r - 0.09,
                            h - 0.69,
                            h - 0.083,
                            -0.465,
                        )
                        flat(
                            w, "Frame", mid + 0.04, r - 0.09, h - 0.71, h - 0.69, -0.462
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
    bar(w, "Cap", a, b, z + 0.03, z + 0.109, -0.61, -0.733)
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
    group("ForkBank" if ne else "F009TrialSurround")
    x = 0
    X = w.l
    bot = 32.27
    H = LINK if ne else 38
    top = z + 2.58 if ne else z + 2.32
    flat(w, "Brick", x, a, bot, H)
    flat(w, "Brick", b, X, bot, H)
    flat(w, "Brick", a, b, top, H)
    flat(w, "Skirt", a, b, bot, z)
    # The slab alone owns the seat to d=-.28. One continuous recessed
    # liner closes light leaks at the meetings. No horizontal jamb bottoms.
    reveal(w, "Iron", a, b, z, top, 0, -0.15, open_base=True)
    reveal(w, "Shadow", a, b, z, top, -0.15, -0.74, open_base=True)
    flat(w, "Liner", a, b, z, top, -0.74)
    face("Shadow", w.pt(a,z,-0.28), w.pt(b,z,-0.28),
         w.pt(b,z,-0.74), w.pt(a,z,-0.74))
    for A, B in [(a, l), (r, b)]:
        if B - A < 0.14:
            bar(w, "Iron", A, B, z, top, -0.023, -0.226)
            continue
        for j in range(1):
            s = A + j * (B - A) / 2
            t = B
            frame(w, s, t, z, z + 2.215, -0.112, "DoorPane")
            bar(w,"Frame",s,t,z+.883,z+1.124,-.085,-.17)
            bar(w, "Cap", s, t, z, z + 0.107, -0.054, -0.14)
            frame(w, s, t, z + 2.215, top, -0.09, "DoorPane")
    n = 6 if ne else 2
    pitch = (r - l) / n
    if not ne:
        group("F009TrialLeaves")
    for j in range(n):
        leaf(w, l + pitch * j + 0.004, l + pitch * (j + 1) - 0.004, z, ne, j)
    bar(w, "Iron", l, r, z + 2.175, z + 2.213, -0.019, -0.17)
    for j in range(n // 2):
        s = l + 2 * j * pitch
        if ne:
            frame(w, s, s + 2 * pitch, z + 2.213, top, -0.077, "DoorPane")
        else:
            bar(w, "Frame", s, s + 2 * pitch, z + 2.213, top, 0, -0.16)
    for j in range(n // 2 + 1):
        s = l + 2 * j * pitch
        bar(w, "Frame", s - 0.025, s + 0.025, z, z + 2.215, -0.085, -0.154)
    # Formed sill with bevel. Stop the threshold at the stiles.
    group("ForkSill" if ne else "F009TrialSill")
    for A,B in [(-0.19, 0.009)]:
        face("Pull", w.pt(l,z+.013,B), w.pt(r,z+.013,B),
             w.pt(r,z+.013,A), w.pt(l,z+.013,A))
    face("Pull", w.pt(l,z,.027), w.pt(r,z,.027),
         w.pt(r,z+.013,.009), w.pt(l,z+.013,.009))
    face("Iron",w.pt(r,z,-.19),w.pt(l,z,-.19),w.pt(l,z+.013,-.19),w.pt(r,z+.013,-.19))
    for s,sgn in [(l,-1),(r,1)]:
        q=[w.pt(s,z,-.19),w.pt(s,z+.013,-.19),w.pt(s,z+.013,.009),w.pt(s,z,.027)]
        face("Pull",*q[::sgn])
    if ne:
        canopy(w)


def facade(w, i, key, h, trial_bay):
    if i in range(2, 7):
        return
    if i == 0 and key == "R03":
        entry("NE")
        return
    if i == 0:
        flat(w,"Brick",0,w.l,LINK,h)
        return
    if i == 19:
        lower(w,h)
    if i == 9:
        # F008/010 remain full-height SurveyHold returns in both exports.
        # Common back wall above an arbitrary editing seam, independent of a sill.
        group("F009Upper")
        flat(w, "Brick", 0, w.l, 38, h)
        if trial_bay:
            entry("SE")
        else:
            group("F009Unresolved")
            flat(w, "Brick", 0, w.l, 32.27, 38)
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
    if i!=19:flat(w, "Brick", 0, w.l, 32.27, h)
    if i in [19, 16]:
        group("Name%03d" % i)
        label(
            w,
            "BECK" if i==19 else "BECK HALL",
            2.02 if i == 19 else 2.32,
            42.66 if i == 19 else 41.62,
            1.115 if i==19 else 2.04,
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
        label(w,"Avenue E",.401,40.338,.41,.07,"White",.045,.04)
        label(w, "Beck Hall", 0.458, 40.201, 0.51, 0.087, "White", 0.045, 0.04)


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
    # R04 includes many returns over the middle, unlike a hollow rail.
    group("R04Backing")
    box3("Cap", 11.5, -12, SE, 14.5, -6.12, SE + 0.28)
    box3("Lintel", 11.64, -11.84, SE + 0.28, 14.36, -6.28, 50.34)
    box3("Frame", 11.56, -11.94, 50.34, 14.44, -6.18, 50.49)
    group("R04Frame")
    for w in [
        Axis(np.array(a), np.array(b))
        for a, b in zip(
            [(11.5, -12), (14.5, -12), (14.5, -6.12), (11.5, -6.12)],
            [(14.5, -12), (14.5, -6.12), (11.5, -6.12), (11.5, -12)],
        )
    ]:
        for i in np.linspace(0.025, w.l - 0.025, round(w.l / 1.4) + 1):
            bar(w, "Iron", i - 0.024, i + 0.024, SE + 0.18, 50.88, 0.015, -0.043)
        for z in [50.31, 50.62, 50.88]:
            bar(w, "Iron", 0, w.l, z, z + 0.05, 0.024, -0.049)
        # No inferred equipment or repeated grille blades. Keep the rail open.
    # 0981 dark short end with diagonal bracing. Keep returns independent.
    group('R04Field')
    box3('Frit',11.66,-11.87,45.86,14.34,-11.835,50.29)
    for a,b,y in [(45.87,50.27,-11.938),(50.27,45.87,-11.904)]:
        block('Frame',(11.63,y,a),(2.74,0,b-a),(0,.031,0),(0,0,.072))
