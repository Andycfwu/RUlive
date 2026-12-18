"""Facade schedules in metres, measured up from NAVD88. Wall distances run left to right."""

from mesh import *
import random

rng = random.Random(55)


def ring(w, m, x, X, z, Z, d, t):
    w.flat(m, x, x + t, z, Z, d)
    w.flat(m, X - t, X, z, Z, d)
    w.flat(m, x + t, X - t, z, z + t, d)
    w.flat(m, x + t, X - t, Z - t, Z, d)


def pane(w, x, X, z, Z, wide):
    w.jamb("Sand", x, X, z, Z, 0, -0.093)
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
        for t in np.arange(bottom + 0.015, Z - 0.02, 0.056):
            w.flat("Shade", x, X, t, t + 0.009, -0.137)
        w.flat("Metal", x, X, bottom, bottom + 0.026, -0.136)
    div = x + (X - x) * (0.39 if wide else 0.67)
    if wide:
        w.bar("Metal", X - 0.24, X - 0.19, z, Z, -0.078, -0.146)
        w.flat("Metal", div + 0.026, X - 0.24, z + 0.34, z + 0.387, -0.086)
    w.bar("Metal", div - 0.026, div + 0.026, z, Z, -0.077, -0.146)
    w.bar("Metal", x, div - 0.026, z + 0.34, z + 0.387, -0.085, -0.146)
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
            w.flat(rng.choice(["Blue", "Glass", "Glass"]), l, l + dx, t, t + dz, d)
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
            curtain(
                w,
                2.75 if east else 0,
                a if east else a - 2.75,
                L,
                h,
                4,
                2,
                -0.18,
                True,
                True,
            )
        w.flat("Metal", x, X, 39.85, 40.62)
        for u in np.arange(x + 0.86, X, 0.86):
            w.flat("Base", u, u + 0.017, 39.85, 40.62, 0.003)
        curtain(
            w,
            x,
            X,
            40.62,
            h,
            7 if name == "SouthBridge" else 2,
            4 if h == L else 6,
            -0.18,
            True,
            True,
        )
    elif name == "Clock":
        if east:
            w.flat("Stone", 0, 1.48, 39.85, h)
            w.flat("Stone", a - 1.48, a, 39.85, h)
            w.flat("Stone", 1.48, a - 1.48, 39.85, 40.92)
            w.flat("Stone", 1.48, a - 1.48, 52.94, h)
            curtain(w, 1.48, a - 1.48, 40.92, 52.94, 2, 4, -0.19)
        else:
            w.flat(m, 0, a, 39.85, h)
    elif name == "Lantern":
        if east:
            curtain(w, 0, 5.95, 57.45, h, 4, 2, -0.24)
            curtain(w, 5.95, a - 0.52, 39.85, h, 2, 7, -0.24)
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
                    curtain(w, x, X, 57.45, h, 3, 2, -0.2)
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
            w.flat("Metal", a, a + (X - x) / 2, z, z + 0.17, -0.04)
            u = mid + (-0.17 if a == x else 0.17)
            for k in [0.89, 1.48]:
                w.bar("Metal", u - 0.019, u + 0.019, z + k, z + k + 0.042, 0.065, -0.17)
            w.bar("Metal", u - 0.023, u + 0.023, z + 0.85, z + 1.56, 0.096, 0.056)
        w.bar("Metal", x, X, z + 2.49, z + 2.58, 0.015, -0.17)
    else:
        w.flat(rng.choice(["Glass", "Frit", "Blue"]), x, X, z, Z, -0.17)
        w.jamb("Metal", x, X, z, Z, 0, -0.17)
        w.bar("Metal", x, x + 0.065, z, Z, 0.012, -0.17)
        w.bar("Metal", X - 0.033, X, z, Z, 0.012, -0.17)
    w.bar("Metal", x, X, z + 3.05, z + 3.13, 0.018, -0.17)
    w.bar("Metal", x, X, Z - 0.09, Z, 0.012, -0.17)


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
    street = (east or (w.v[1] < -0.99 and w.p[1] > -10)) and a > 4
    if a < 2.7:
        w.flat("Stone", 0, a, 34.35, 39.85)
        return
    n = max(1, round(a / (1.61 if street else 3.22)))
    for i in range(n):
        x = i * a / n
        X = (i + 1) * a / n
        if street and (i > 0 or a < 40):
            w.flat("Base", x, X, 34.35, h)
            shop(w, x, X, h, 39.85, i % 9 == 4)
            if i % 9 == 4:
                w.bar("Base", x, X, 34.7, h, 0.147, -0.18)
        elif street:
            w.flat("Stone", x, X, 34.35, 39.85)
        else:
            w.flat("Brick", x, X, 34.35, 36.24)
            w.flat("Brick", x, X, 38.18, 39.85)
            w.flat("Brick", x, x + 0.6, 36.24, 38.18)
            w.flat("Brick", X - 0.6, X, 36.24, 38.18)
            pane(w, x + 0.6, X - 0.6, 36.24, 38.18, True)
    if street:
        for j in range(2, n, 4):
            u = (j - 0.51 if j % 9 in (4, 5) else j + 0.46) * a / n
            if j % 9 == 5:
                u = (j + 0.51) * a / n
            xx, yy, _ = w.pt(u, 0, 0.41)
            w.bar("Metal", u - 0.31, u + 0.31, 39.73, 39.85, 0.73, -0.1)
            disk("Metal", xx, yy, 0.269, 34.6, 39.85)
            disk("Cap", xx, yy, 0.281, 34.65, h + 0.13)
            disk("Metal", xx, yy, 0.29, 39.73, 39.86)
        w.bar("Metal", 0, a, 38.86, 39.03, 1.89, 1.77)
        for k in range(9):
            w.bar("Metal", 0, a, 38.91, 38.994, 0.26 + k * 0.184, 0.168 + k * 0.184)
        for l in np.arange(0.12, a - 0.07, 1.31):
            w.bar("Metal", l, l + 0.064, 38.815, 38.91, 1.8, -0.03)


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
    cap(p, 39.85, "Ceiling", True)
    for w in walls(p):
        if w.v[0] < -0.9:
            continue
        w.bar("Cap", 0, w.l, L - 0.03, L + 0.17, 0.055, -0.19)
        ordinary(w, 0, w.l, L)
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
    radial("Metal", 0, -0.129, 0.129, 0.258, 0, 0.32)
    group("Transitions")
    for i in range(3):
        for y, sign in [(-89.8, -1), (-74.35, 1)]:
            Y = y + sign * i * 0.37
            cube(
                "Base",
                -130,
                min(Y, Y + sign * 0.37),
                34.91,
                -110,
                max(Y, Y + sign * 0.37),
                35.49 - 0.15 * i,
            )
    for y in [-89.45, -74.7]:
        for x, z in [(-110.25, 35.63), (-108.73, 35.19)]:
            disk("Metal", x, y, 0.032, z, z + 0.96, 10)
        block(
            "Metal",
            (-110.43, y - 0.031, 36.59),
            (1.86, 0, -0.54),
            (0, 0.062, 0),
            (0, 0, 0.06),
        )
    group("Soffit")
    for y, Y in [(-100.17, -94.39), (-71.68, -65.38)]:
        for t in np.arange(y + 0.08, Y, 0.18):
            cube("Sand", -129.17, t, 39.814, -114.52, t + 0.027, 39.85)
        for x in [-127, -121.7, -116]:
            for t in [y + 1.48, Y - 1.48]:
                disk("Dial", x, t, 0.104, 39.793, 39.85, 12)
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
    # Landing nosings and slim horizontal panel edges at the glazed entry.
    group("Thresholds")
    for i in range(4):
        z = 35.63 if not i else 35.49 - (i - 1) * 0.15
        x = -110 + 0.47 * i
        cube("Metal", x - 0.082, -89.795, z - 0.031, x + 0.009, -74.355, z + 0.006)
    for y in np.arange(-89.74, -74.4, 0.85):
        cube("Vents", -112.74, y, 35.63, -110.1, y + 0.012, 35.636)
