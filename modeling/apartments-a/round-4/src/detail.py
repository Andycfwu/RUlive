"""Facade schedules in metres, measured up from NAVD88. Wall distances run left to right."""

from mesh import *
from field import west as rear_panels,passage
import random
from tower import lights, pivot

rng = random.Random(55)


def ring(w, m, x, X, z, Z, d, t):
    w.flat(m, x, x + t, z, Z, d)
    w.flat(m, X - t, X, z, Z, d)
    w.flat(m, x + t, X - t, z, z + t, d)
    w.flat(m, x + t, X - t, Z - t, Z, d)


def mounted(w,m,a,b,h,H,d,D):
    w.flat(m,a,b,h,H,d)
    if H-h>b-a:
        for u,v in [(a,1),(b,-1)]:
            q=[w.pt(u,h,d),w.pt(u,H,d),w.pt(u,H,D),w.pt(u,h,D)]
            face(m,*q[::v])
    else:
        for z,v in [(h,-1),(H,1)]:
            q=[w.pt(a,z,d),w.pt(b,z,d),w.pt(b,z,D),w.pt(a,z,D)]
            face(m,*q[::v])

def pane(w, x, X, z, Z, wide):
    # Pier and head only. The projecting metal sill owns the return at z.
    for a,b,c,e in [(X,z,X,Z),(X,Z,x,Z),(x,Z,x,z)]:
        face("Sand",w.pt(a,b),w.pt(c,e),w.pt(c,e,-.093),w.pt(a,b,-.093))
    ring(w, "Metal", x, X, z, Z, -0.093, 0.058)
    x += 0.058
    X -= 0.058
    z += 0.058
    Z -= 0.058
    w.jamb("Joint", x, X, z, Z, -0.093, -0.146)
    w.flat(rng.choice(["Glass", "Glass", "Blue", "Frit"]), x, X, z, Z, -0.146)
    if rng.random() < 0.68:
        bottom = Z - (Z - z) * rng.choice([0.18, 0.4, 0.77, 0.97])
        w.flat(rng.choice(["Shade", "Blind"]), x, X, bottom, Z, -0.14)
        w.flat("Metal", x, X, bottom, bottom + 0.026, -0.136)
    div = x + (X - x) * (0.39 if wide else 0.67)
    if wide:
        mounted(w,"Metal", X - 0.24, X - 0.19, z, Z, -0.078, -0.146)
        w.flat("Metal", div + 0.026, X - 0.24, z + 0.34, z + 0.387, -0.086)
    mounted(w,"Metal", div - 0.026, div + 0.026, z, Z, -0.077, -0.146)
    mounted(w,"Metal", x, div - 0.026, z + 0.34, z + 0.387, -0.085, -0.146)
    w.bar("Metal", x - 0.118, X + 0.118, z - 0.123, z - 0.058, 0.092, -0.095)


def ordinary(w, a, b, h, low=39.85):
    n = max(1, round((b - a) / 3.23))
    pitch = (b - a) / n
    if pitch < 2.12:
        w.flat("Brick", a, b, low, h)
        return
    for j in range(n):
        lo = a + j * pitch
        hi = lo + pitch
        mid = lo + 0.5 * pitch
        wide = j % 5 in [0, 3] and pitch > 2.65
        width = 2.03 if wide else 1.28
        x, X = mid - width / 2, mid + width / 2
        w.flat("Brick", lo, x, low, h)
        w.flat("Brick", X, hi, low, h)
        z0 = low
        for i in reversed(range(4 if h == L else (2 if low == L else 6))):
            z = h - 3.12 - 3.24 * i
            w.flat("Brick", x, X, z0, z)
            pane(w, x, X, z, z + 1.77, wide)
            z0 = z + 1.77
        w.flat("Brick", x, X, z0, h)
        if j % 3 == 0 and j:
            w.flat("Base", lo - 0.012, lo + 0.012, low, h, 0.004)


def curtain(w, x, X, z, Z, n, k, d=-0.13, fin=False, rail=False):
    # One opaque tinted surface per light. Transom and spandrel sit in front.
    w.jamb("Metal", x, X, z, Z, 0, d)
    dx = (X - x) / n
    dz = (Z - z) / k
    for i in range(n):
        l = x + i * dx
        for j in range(k):
            t = z + j * dz
            shade = rng.choice(["Blue", "Glass", "Glass"])
            w.flat(shade, l, l + dx, t, t + dz, d)
        a = l if i == 0 else l - 0.032
        w.bar("Metal", a, l + 0.032, z, Z, d + 0.115, d)
    w.bar("Metal", X - 0.044, X, z, Z, d + 0.115, d)
    for j in range(k + 1):
        t = z + j * dz
        w.bar("Metal", x, X, max(z, t - 0.035), min(Z, t + 0.035), d + 0.094, d)
        if j < k:
            w.flat("Frit", x, X, t + 0.035, t + 0.44, d + 0.012)
            w.flat("Metal", x, X, t + 0.43, t + 0.475, d + 0.05)
            if rail:
                w.bar("Metal", x, X, t + dz - 0.63, t + dz - 0.58, d + 0.09, d)
            if fin and j:
                w.bar(
                    "Metal", x - 0.065, X + 0.065, t - 0.045, t + 0.058, 0.51, d + 0.095
                )
                for i in range(1, n):
                    w.bar(
                        "Cap",
                        x + i * dx - 0.024,
                        x + i * dx + 0.024,
                        t - 0.19,
                        t - 0.045,
                        0.42,
                        d + 0.09,
                    )


def lounge(w, a, b):
    x = a + 0.19 * (b - a)
    X = b - 0.15 * (b - a)
    w.flat("Brick", a, x, 39.85, L)
    w.flat("Brick", X, b, 39.85, L)
    start = 39.85
    for z in [40.82, 47.28]:
        w.flat("Brick", x, X, start, z)
        curtain(w, x, X, z, z + 5.34, 4, 2, -0.32, False, True)
        start = z + 5.34
    w.flat("Brick", x, X, start, L)
    w.bar("Metal", x - 0.23, X + 0.23, 40.63, 41.16, 0.46, -0.01)


def elevation(w, name, h, m):
    a = w.l
    east = w.v[0] > 0.99
    west = w.v[0] < -0.99
    north = w.v[1] > 0.99
    south = w.v[1] < -0.99
    # Exclude party walls. The taller portions still need a return.
    if "Bridge" in name and (north or south):
        return
    if name.startswith("Shoulder") and (
        north or (east and name.endswith("1")) or (west and name.endswith("0"))
    ):
        return
    if name == "Clock" and west:
        return
    if name == "Return" and south and a > 12 and w.p[1] < -60:
        w.flat("Brick", 0, 5.248, L, h)
        w.flat("Brick", a - 5.052, a, L, h)
        return
    if name == "Southwest" and north:
        w.flat("Brick", 0, 5.02, 39.85, h)
        w.flat("Brick", 9.87, a, 39.85, h)
        for x in [0, 9.87]:
            w.bar(
                "Cap",
                x,
                x + (5.02 if x == 0 else a - x),
                h - 0.03,
                h + 0.2,
                0.055,
                -0.22,
            )
        return
    w.bar(
        "Metal" if m != "Brick" else "Cap",
        -0.025,
        a + 0.025,
        h - 0.015,
        h + 0.19,
        0.049,
        -0.21,
    )
    if m == "Brick":
        w.bar("Base", 0, a, 39.84, 40.06, 0.025, -0.02)
        if name == "Return" and east and -80 < w.p[0] < -79 and a > 7:
            w.flat("Brick", 0, a, L, L + 0.8)
            for z in [L + 0.8, L + 4.04]:
                for i in range(2):
                    x = i * a / 2
                    w.flat("Brick", x, x + 0.86, z, z + 1.77)
                    w.flat("Brick", x + a / 2 - 0.86, x + a / 2, z, z + 1.77)
                    pane(w, x + 0.86, x + a / 2 - 0.86, z, z + 1.77, True)
                w.flat("Brick", 0, a, z + 1.77, min(z + 3.24, h))
        elif name == "Return" and east and 10 < a < 11:
            w.flat("Brick", 0, a, 39.85, 40.62)
            curtain(w, 0, a, 40.62, L, 7, 4, -0.36, True, True)
            ordinary(w, 0, a, h, L)
        elif east and name == "Southwest" and a < 10:
            ordinary(w, 0, 2.39, h)
            lounge(w, 2.39, a)
        elif name.startswith("Shoulder") and east:
            lounge(w, 0, a)
        elif south and name.startswith("Shoulder"):
            ordinary(w, 0, a, h)
        else:
            ordinary(w, 0, a, h)
    elif "Bridge" in name:
        x, X = 0, a
        if name == "NorthBridge":
            x, X = (0, 2.75) if east else (a - 2.75, a)
            lights(
                w,
                2.75 if east else 0,
                a if east else a - 2.75,
                L,
                h,
                4,
                2,
                -0.18,
                "bridge",
            )
        w.flat("Metal", x, X, 39.85, 40.62)
        for u in np.arange(x + 0.86, X, 0.86):
            w.flat("Base", u, u + 0.017, 39.85, 40.62, 0.003)
        lights(
            w,
            x,
            X,
            40.62,
            h,
            6 if name == "SouthBridge" else 2,
            4 if h == L else 6,
            -0.18,
            "bridge",
        )
    elif name == "Clock":
        if east:
            w.flat("Stone", 0, 1.48, 39.85, h)
            w.flat("Stone", a - 1.48, a, 39.85, h)
            w.flat("Stone", 1.48, a - 1.48, 39.85, 40.92)
            w.flat("Stone", 1.48, a - 1.48, 52.94, h)
            lights(w, 1.48, a - 1.48, 40.92, 52.94, 2, 4, -0.19, "dial")
            w.bar("Silver", 1.40, a - 1.40, 40.852, 40.92, 0.04, -0.18)
            for x in [1.48, a - 1.54]:
                w.bar("Silver", x, x + 0.06, 40.92, 52.94, 0.017, -0.187)
        else:
            w.flat(m, 0, a, 39.85, h)
    elif name == "Lantern":
        if east:
            lights(w, 0, 5.95, 57.45, h, 3, 2, -0.24, "crown")
            lights(w, 5.95, a - 0.52, 39.85, 57.45, 2, 5, -0.24, "side")
            lights(w, 5.95, a - 0.52, 57.45, h, 2, 2, -0.24, "crown")
            w.bar("Frit", 5.95, a - 0.52, 57.17, 57.51, -0.10, -0.22)
            for z in np.arange(40.41, h - 0.55, 0.73):
                w.flat("Cap", a - 0.52, a, z, z + 0.016, 0.004)
            w.bar("Silver", a - 0.55, a - 0.485, 39.85, h - 0.48, 0.034, -0.253)
            w.bar("Cap", -0.27, a + 0.27, h - 0.527, h - 0.48, 1.038, -0.24)
            for u in np.arange(0.54, a, 0.99):
                w.flat("Base", u, u + 0.016, h - 0.48, h + 0.18, 1.051)
                w.bar("Base", u, u + 0.016, h - 0.539, h - 0.527, 1.04, -0.235)
            w.flat("Metal", a - 0.52, a, 39.85, h)
            w.bar("Metal", -0.28, a + 0.28, h - 0.48, h + 0.19, 1.05, -0.25)
            w.bar("Metal", -0.09, 0.09, 57.45, h, 0.035, -0.28)
        elif west:
            curtain(w, 0, a, 39.85, h, 6, 7, -0.17)
        else:
            # Metal side panels flank both bridges. High south glazing turns the corner.
            lo, hi = (4.8, 9.65) if south else (3.8, 8.65)
            for x, X, z in [
                (0, lo, 39.85),
                (lo, hi, L if south else H),
                (hi, a, 39.85),
            ]:
                if south and X == a:
                    w.flat("Metal", x, X, z, 57.45)
                    lights(w, x, X, 57.45, h, 4, 2, -0.2, "crown")
                else:
                    w.flat("Metal", x, X, z, h)
                for t in np.arange(z + 0.68, h - 0.03, 0.68):
                    if south and X == a and t > 57.45:
                        break
                    w.flat("Base", x, X, t, t + 0.022, 0.004)


def shop(w, x, X, z, Z, door=False):
    mid = (x + X) * 0.5
    if door:
        w.flat("Door", x, X, z, Z, -0.17)
        w.jamb("Metal", x, X, z, Z, 0, -0.17)
        for a in [x, mid]:
            ring(w, "Metal", a, a + (X - x) / 2, z, z + 2.49, -0.047, 0.084)
            right = a + (X - x) / 2
            w.jamb(
                "Metal", a + 0.084, right - 0.084, z + 0.084, z + 2.406, -0.047, -0.17
            )
            ring(
                w,
                "Joint",
                a + 0.084,
                right - 0.084,
                z + 0.084,
                z + 2.406,
                -0.148,
                0.021,
            )
            w.bar("Metal", a, right, z, z + 0.17, -0.04, -0.162)
            u = mid + (-0.17 if a == x else 0.17)
            for k in [0.89, 1.48]:
                w.bar("Metal", u - 0.019, u + 0.019, z + k, z + k + 0.042, 0.065, -0.17)
            w.bar("Metal", u - 0.023, u + 0.023, z + 0.85, z + 1.56, 0.096, 0.056)
        w.bar("Metal", x, X, z + 2.49, z + 2.58, 0.015, -0.17)
    else:
        pane = rng.choice(["ShopLight", "ShopSmoke", "ShopLight"])
        w.flat(pane, x, X, z, Z, -0.17)
        w.bar("Metal", x, X, z, z + 0.12, 0.025, -0.165)
        ring(w, "Joint", x + 0.065, X - 0.033, z + 0.12, z + 3.05, -0.151, 0.023)
        w.jamb("Metal", x, X, z, Z, 0, -0.17)
        w.bar("Metal", x, x + 0.065, z, Z, 0.012, -0.17)
        w.bar("Metal", X - 0.033, X, z, Z, 0.012, -0.17)
    w.flat("Frit", x, X, z + 3.13, Z - 0.09, -0.144)
    w.bar("Metal", x, X, z + 3.05, z + 3.13, 0.018, -0.17)
    w.bar("Metal", x, X, Z - 0.09, Z, 0.012, -0.17)


def preserve_sequence(a):
    # Reserve previous pane and blind decisions so replacing this run cannot
    # change any later surface, including the clock lobby and the other passage.
    for _ in range(max(1,round(a/3.22))):
        rng.randrange(4)
        if rng.random()<.68:
            rng.randrange(4)
            rng.randrange(2)

def base(w, name, h, m):
    a = w.l
    east = w.v[0] > 0.99
    if name == "Entry":
        if w.v[0] < -0.99:
            return
        if east:
            w.flat(m, 0, 0.98, 34.35, 39.85)
            w.flat(m, a - 0.98, a, 34.35, 39.85)
            w.flat("Base", 0.98, a - 0.98, 34.35, h)
            for x, X in [(0.98, 1.97), (1.97, 3.98), (3.98, a - 0.98)]:
                shop(w, x, X, h, 39.85, x == 1.97)
            w.bar("Metal", 0.48, a + 2.91, 38.77, 39.19, 2.38, -0.06)
            for u in np.arange(0.74, a + 2.9, 0.77):
                w.bar("Base", u, u + 0.018, 38.77, 39.19, 2.39, 2.38)
                w.bar("Metal", u, u + 0.03, 38.749, 38.77, 2.38, 0.01)
            for u in [1.3, 3.8, 6.3]:
                xx, yy, _ = w.pt(u, 0, 1.87)
                disk("Dial", xx, yy, 0.094, 38.728, 38.77, 12)
            w.bar("Cap", 0.48, a + 2.91, 39.19, 39.245, 2.4, -0.04)
        else:
            w.flat(m, 0, a, 34.35, 39.85)
        return
    if name == "Core" and east:
        w.flat("Base", 5.95, a, 34.35, h)
        curtain(w, 5.95, a, h, 39.85, 3, 1, -0.24)
        return
    if name == "Core":
        if abs(w.v[1]) > 0.99:
            w.flat("Stone", 0, 4, 34.35, 39.85)
            w.flat("Stone", 9, a, 34.35, 39.85)
            w.flat("Base", 4, 9, 34.35, h)
            for i in range(4):
                shop(w, 4 + i * 1.25, 5 + i * 1.25 + 0.25, h, 39.85)
        else:
            w.flat("Stone", 0, a, 34.35, 39.85)
        return
    if (
        east and (name == "SouthBase" or w.p[0] < -110 or (w.p[0] > -80 and w.p[1] < 0))
    ) or (w.v[1] < -0.99 and w.p[1] > -10):
        return  # shop schedule replaces these wall strips
    if name=="SouthBase" and w.v[0]<-.99 and a>20:
        preserve_sequence(a)
        rear_panels(w)
        return
    if name=="SouthBase" and w.v[1]>.99:
        preserve_sequence(a)
        w.flat("Stone",0,a,34.35,39.85)
        w.flat("Base",0,a,34.45,35.59,.004)
        for u in np.arange(1.5,a,1.5):
            w.flat("Joint",u,u+.011,35.59,39.85,.006)
        return
    if a < 2.7:
        w.flat("Stone", 0, a, 34.35, 39.85)
        return
    n = max(1, round(a / 3.22))
    for i in range(n):
        x = i * a / n
        X = (i + 1) * a / n
        w.flat("Brick", x, X, 34.35, 36.24)
        w.flat("Brick", x, X, 38.18, 39.85)
        w.flat("Brick", x, x + 0.6, 36.24, 38.18)
        w.flat("Brick", X - 0.6, X, 36.24, 38.18)
        pane(w, x + 0.6, X - 0.6, 36.24, 38.18, True)


def extras():
    group("EndBay")
    # A third to fifth floor extension on the short arm, offset from the line of the upper two levels.
    p = Polygon(
        [
            tuple(A.exterior.coords[4]),
            (-76.48, -4.763),
            (-76.401, 2.889),
            tuple(A.exterior.coords[3]),
        ]
    )
    cap(p, L, "Roof")
    cap(p, 39.85, "Metal", True)
    for y in np.arange(-4.65,2.84,.91):
        cube("Joint",-79.23,y,39.842,-76.55,y+.015,39.85)
    cube("Joint",-77.86,-4.66,39.841,-77.845,2.815,39.85)
    for w in walls(p):
        if w.v[0] < -0.9:
            continue
        w.bar("Cap", 0, w.l, L - 0.03, L + 0.17, 0.055, -0.19)
        if w.v[1]<-.9 or w.v[0]>.9:
            w.flat("Silver",0,w.l,39.85,40.58)
            end=w.l if w.v[1]<-.9 else 3.27
            curtain(w,0,end,40.58,L,2,4,-.135,False,True)
            for z in [40.58+i*(L-40.58)/4 for i in range(5)]:
                w.bar("Silver",0,end,z-.116,z+.053,.275,-.09)
            w.bar("Silver",.004,.125,40.58,L,.043,-.18)
            w.bar("Silver",end-.125,end-.004,40.58,L,.043,-.18)
            if end<w.l:ordinary(w,end,w.l,L,40.58)
        else:ordinary(w, 0, w.l, L)
    group("Timepiece")
    center = np.array([-112.75, -81.125, 55.19])

    def radial(m, i, start, end, width, d, depth):
        t = i * math.pi / 6
        u = np.array([0, math.sin(t), math.cos(t)])
        v = np.array([0, -math.cos(t), math.sin(t)])
        block(
            m,
            center + [d, 0, 0] + start * u - width / 2 * v,
            (end - start) * u,
            width * v,
            (depth, 0, 0),
        )

    for i in range(12):
        radial("Hands", i, 1, 1.53, 0.176, 0, 0.11)
        radial("Dial", i, 1.035, 1.5, 0.123, 0.11, 0.035)
    radial("Hands", 9.74, -0.27, 0.88, 0.138, 0.157, 0.065)
    radial("Hands", 7.18, -0.31, 1.23, 0.098, 0.231, 0.055)
    group("ClockHub")
    pivot(center)
    for i in [9.74, 7.18]:
        radial(
            "Silver",
            i,
            0.11,
            0.85 if i > 8 else 1.19,
            0.053,
            0.2225 if i > 8 else 0.2865,
            0.009,
        )
    group("Soffit")
    for y, Y in [(-100.17, -94.39), (-71.68, -65.38)]:
        for t in np.arange(y + 0.08, Y, 0.18):
            cube("Sand", -129.17, t, 39.814, -114.52, t + 0.027, 39.85)
        for x in [-127, -121.7, -116]:
            for t in [y + 1.48, Y - 1.48]:
                disk("Dial", x, t, 0.104, 39.793, 39.85, 12)
    passage()
    group("RoofPlant")
    # Visible envelopes only, from high returns and mosaic. No plant specification implied.
    for x, y, X, Y, z, t in [
        (-124.55, -126, -121.65, -116, L, 56.8),
        (-128.45, -132.4, -121.8, -128.8, L, 56.75),
        (-124.5, -108, -120.3, -105.8, L, 55.7),
        (-122.97, -39.8, -120.16, -30.8, H, 63.7),
        (-110.3, -0.55, -100.65, 2.9, H, 63.66),
        (-91.65, 3.14, -88.7, 8.93, H, 63.78),
        (-121.8, -3.42, -117.8, 0.84, H, 63.3),
    ]:
        cube("Cap", x, y, z, X, Y, z + 0.24)
        cube("Base", x, y, z + 0.24, X, Y, t - 0.12)
        cube("Metal", x - 0.06, y - 0.06, t - 0.12, X + 0.06, Y + 0.06, t)
    for x, y, X, Y, z in [
        (-127, -128, -116, -112, L),
        (-126, -45, -117.5, -29.75, H),
        (-117, -1.4, -98, 7, H),
    ]:
        for w in walls(box(x, y, X, Y)):
            w.bar("Vents", 0, w.l, z, z + 1.91, 0.05, -0.079)
            for t in np.arange(z + 0.25, z + 1.9, 0.23):
                w.bar("Metal", 0, w.l, t, t + 0.058, 0.092, 0.05)
            w.bar("Metal", -0.1, w.l + 0.1, z + 1.91, z + 2, 0.11, -0.11)
