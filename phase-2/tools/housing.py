"""Block out the measured stepped masses with separate, adjustable facade studies."""

import json
import math

import numpy as np
import shapely as sh
from shapely.geometry import box
from terrain import (
    B,
    Z,
    add,
    beam,
    blocks,
    cube_faces,
    cuboid,
    dump,
    elev,
    levels,
    prism,
    rod,
    sheet,
    surface,
)

cuts = {}
audit = {}


def section(k, label, p, z, voids, mat="Chalk"):
    if p.is_empty:
        return
    name = "Mass " + k + " / " + label
    normal = p
    for idx, (opening, head) in enumerate(voids):
        part_ = normal.intersection(opening)
        if part_.area > 0.01:
            sheet("Facade " + k + " / Passage floor", "Walk", part_, lambda p: elev(p) + 0.067, 1.0)
            prism(name + " lintel " + str(idx + 1), mat, part_, head, z)
            surface("Facade " + k + " / Soffits", "Soffit", part_, head - 0.014)
        normal = normal.difference(opening)
    prism(name, mat, normal, 30, z)
    if p.area > 10:
        # Slight inset shadow line around each main roof, with the top at the observed plane.
        inset = p.buffer(-0.34, join_style=2)
        if inset.area > 3:
            prism("Facade " + k + " / Roof rims", "Trim", p - inset, z + 0.008, z + 0.23)
            surface("Facade " + k + " / Roof field", "Roof", inset, z + 0.014)
    audit.setdefault(k, []).append(dict(part=label, area=p.area, top=z))


def masses():
    # A's mapped central apron includes ground beyond the elevated walls.
    # The tower and the links use the scan outline inside the GIS apron.
    a = blocks["A"]
    acore = a.intersection(box(-129.35, -102.57, -114.15, -62.64))
    a = a.difference(box(-141, -102.57, -103, -62.64)).union(acore)
    voidA = [(box(-141, -94.4, -107, -84.15), 39.82), (box(-141, -74.45, -107, -68.4), 39.82)]
    section("A", "Southwest", a.intersection(box(-150, -160, -50, -84.15)), levels[1], voidA)
    section("A", "Clock volume", a.intersection(box(-150, -84.15, -50, -74.45)), levels[3], voidA)
    section("A", "North link", a.intersection(box(-150, -74.45, -50, -68.4)), levels[1], voidA)
    section("A", "Return", a.intersection(box(-150, -68.4, -50, 15)), levels[2], voidA)
    for k, idx in [("B", 4), ("C", 7)]:
        b = blocks[k]
        if k == "B":
            high = box(-60, 9.61, 28, 65) | box(-45.35, -15, -30.8, 11)
            low = box(34, 9.87, 60, 64)
            voids = [(box(34, 29.6, 56, 37.2), 40.53), (box(-23.5, -11, -14.7, 6.1), 42.0)]
        else:
            high = box(105, 9.92, 195, 62) | box(167.65, -12, 182.35, 11)
            low = box(80, 9.87, 105, 65)
            voids = [(box(82, 29.6, 103, 37.2), 40.53), (box(151.5, -14, 160.05, 14), 41.54)]
        section(k, "Garden", b & low, levels[idx], voids, "Stone")
        section(k, "Joyce Kilmer", b - (low | high), levels[idx + 1], voids)
        section(k, "Upper wings", b & high, levels[idx + 2], voids)
    section("D", "Service", blocks["D"], levels[10], [])
    for k, rows in audit.items():
        area = sum(t["area"] for t in rows)
        print(k, "mass plan", round(area, 2), "GIS", round(blocks[k].area, 2))
        if k != "A":
            assert abs(area - blocks[k].area) < 0.01
    (B / "volumes.json").write_text(json.dumps(audit, indent=1))


# Facade strips use tangents of the actual footprint edges. +depth faces the viewer.
class Wall:
    def __init__(self, k, p, q, label="Window groups"):
        self.k = k
        self.name = "Facade " + k + " / " + label
        self.p = np.array(p)
        delta = np.array(q) - self.p
        self.L = np.linalg.norm(delta)
        self.u = delta / self.L
        self.v = np.array([self.u[1], -self.u[0]])

    def pt(self, u, d, z):
        return (*list(self.p + self.u * u + self.v * d), z)

    def elem(self, m, u1, u2, z1, z2, d=0.07, back=-0.035):
        assert d > back and u2 > u1 and z2 > z1, (self.name, u1, u2, z1, z2)
        add(
            self.name,
            m,
            [
                self.pt(u, f, z)
                for z in (z1, z2)
                for u, f in [(u1, d), (u2, d), (u2, back), (u1, back)]
            ],
            cube_faces,
        )

    def window(self, u, w, sill, height=1.72, double=False):
        e = self.elem
        l = u - w / 2
        r = u + w / 2
        e("Reveal", l - 0.06, r + 0.06, sill - 0.055, sill + height + 0.055, 0.039)
        e("Window", l + 0.03, r - 0.03, sill + 0.04, sill + height - 0.03, 0.05, 0.036)
        e("Trim", l - 0.085, r + 0.085, sill - 0.105, sill - 0.02, 0.16)
        if double:
            e("Trim", u - 0.032, u + 0.032, sill, sill + height, 0.09)

    def screen(self, u1, u2, z1, z2, n, rows=1, d=0.135, mat="Glazing", back=-0.11):
        e = self.elem
        e(mat, u1, u2, z1, z2, d, back)
        for u in np.linspace(u1, u2, n + 1):
            e("Frame", u - 0.037, u + 0.037, z1, z2, d + 0.09, d - 0.024)
        for z in np.linspace(z1, z2, rows + 1):
            e("Trim", u1, u2, z - 0.06, z + 0.06, d + 0.14, d - 0.02)

    def door(self, u, z, d=0.26):
        self.elem("Trim", u - 1.14, u + 1.14, z, z + 2.6, d + 0.08, d - 0.16)
        for i in [-0.5, 0.5]:
            self.elem("Window", u + i - 0.43, u + i + 0.43, z + 0.12, z + 2.38, d + 0.11, d + 0.02)
            self.elem(
                "Frame",
                u + i * 0.18 - 0.024,
                u + i * 0.18 + 0.024,
                z + 0.86,
                z + 1.43,
                d + 0.18,
                d + 0.10,
            )

    def shade(self, a, b, z, d=1.6):
        if self.name.endswith("Cinema"):
            for u in np.arange(a, b - 0.08, 0.24):
                self.elem("Trim", u, u + 0.097, z, z + 0.103, d)
        else:
            self.elem("Trim", a, b, z, z + 0.105, d)
        self.elem("Frame", a, b, z - 0.14, z + 0.08, d + 0.03, d - 0.12)
        for u in np.linspace(a + 0.18, b - 0.18, 1 + round((b - a) / 2.65)):
            self.elem("Frame", u - 0.043, u + 0.043, z - 0.17, z, d)

    def storefront(self, a, b, top, doors):
        height = min(Z(*self.pt(v, 0, 0)[:2]) for v in (a, b)) - 0.1
        self.screen(a, b, height - 0.15, top, round((b - a) / 1.48), d=0.185)
        self.elem("Frame", a, b, top - 1.05, top - 0.98, 0.34)
        self.shade(a, b, top - 0.29)
        for u in np.linspace(a + 0.23, b - 0.23, 1 + round((b - a) / 7.65)):
            rod(
                self.name,
                "Trim",
                self.pt(u, 0.36, height - 0.15),
                self.pt(u, 0.36, top - 0.36),
                0.24,
                14,
            )
        for u in doors:
            self.door(u, Z(*self.pt(u, 0, 0)[:2]) + 0.044)


def windows():
    # Top-floor cadence tied to the measured steps, first floor reserved for storefronts.
    for k in "ABC":
        loop = sh.orient_polygons(blocks[k]).exterior.coords
        for p, q in zip(loop, loop[1:]):
            wall = Wall(k, p, q)
            if wall.L < 5:
                continue
            count = max(1, round(wall.L / 3.44))
            for j in range(count):
                u = (j + 0.5) * wall.L / count
                x, y = wall.pt(u, 0, 0)[:2]
                if k == "A":
                    if -103 < y < -62 and x < -105:
                        continue
                    top = levels[1] if y < -94 else levels[2]
                    if x > -114.7 and x < -114 and -15 < y < -8:
                        continue
                else:
                    low = (k == "B" and x > 33 and y > 10) or (k == "C" and x < 103 and y > 10)
                    high = (k == "B" and ((x < 28 and y > 10) or (-45.35 < x < -30.8))) or (
                        k == "C" and ((x > 105 and y > 10) or (167.65 < x < 182.35))
                    )
                    top = levels[4 if low else (6 if high else 5)]
                    if y < -4 and (
                        (k == "B" and -24.4 < x < -12.6) or (k == "C" and 150.8 < x < 160.7)
                    ):
                        continue
                    if k == "B" and y < -4 and any(abs(x - v) < 1.9 for v in (-6.7, 6.1, 18.9)):
                        continue
                n = 2 if top < 50 else 4 if top < 58 else 6
                for row in range(n):
                    z = top - 3.19 - row * 3.22
                    if z < Z(x, y) + 4.24:
                        continue
                    if k in "BC" and y < -4 and (x > 33 and x < 52 or 86 < x < 104) and z < 47:
                        continue
                    if y < -4 and k == "B" and -46 < x < -30 and z > 53:
                        continue
                    ispair = j % 4 in (0, 2)
                    wall.window(u, 1.74 if ispair else 1.04, z, 1.68, ispair)


def clock():
    w = Wall("A", (-114.15, -84.15), (-114.15, -74.45), "Lantern")
    w.screen(0, 9.7, 35.52, 63.25, 6, 7, 0.21)
    w.elem("Trim", -0.6, 10.3, 63.25, 63.79, 1.18)
    w.elem("Tower", 0.1, 6.25, 35.48, 56.4, 1.28)
    w.screen(1.56, 4.8, 40.6, 51.6, 2, 3, 1.34)
    w.screen(1.12, 5.25, 35.48, 39.72, 3, 1, 1.34)
    w.door(3.2, 35.62, 1.55)
    w.shade(0.4, 9.5, 39.17, 3.3)
    for j in range(12):
        a = math.pi * 2 * j / 12

        def hand(d):
            return w.pt(3.16 + d * math.sin(a), 1.43, 54.03 + d * math.cos(a))

        beam(w.name, "Trim", hand(1.32), hand(1.73), 0.145)
    mid = w.pt(3.16, 1.52, 54.03)
    for a, b in [(2.16, 54.56), (3.71, 55.24)]:
        beam(w.name, "Iron", mid, w.pt(a, 1.52, b), 0.16)
    for y0, y1 in [(-94.4, -84.15), (-74.45, -68.4)]:
        s = Wall("A", (-114.15, y0), (-114.15, y1), "Glazed links")
        s.screen(0.06, s.L - 0.06, 40.38, 53.55, round(s.L / 1.55), 4)
        for z in (43.7, 47, 50.3):
            s.elem("Frame", 0, s.L, z, z + 0.12, 0.74)
        s.elem("Trim", -0.2, s.L + 0.18, 39.79, 40.45, 0.44)
        for x in [-114.3, -128.8]:
            rod(s.name, "Trim", (x, y0 + 0.77, 34.7), (x, y0 + 0.77, 39.9), 0.29, 16)
    # This landing and its three transitions approximate the observed 0.53 m relief.
    g = "Facade A / Clock landing"
    cuboid(g, "Walk", -134, -90.5, 35.18, -110, -72.1, 35.64)
    for j in range(3):
        x = -110 + 0.47 * j
        cuboid(g, "Trim", x, -90.45, 34.95, x + 0.47, -72.1, 35.52 - 0.155 * j)
    for y0 in (-89, -74.8):
        for x, h in [(-110.2, 35.64), (-108.72, 35.19)]:
            rod(g, "Steel", (x, y0, h), (x, y0, h + 0.92), 0.032)
        beam(g, "Steel", (-110.4, y0, 36.62), (-108.6, y0, 36.07), 0.054)
    for y0, y1, doors in [(-142.5, -102.8, [6, 18, 32]), (-62.4, -5.1, [6, 20, 33, 47])]:
        w = Wall("A", (-114.43, y0), (-114.43, y1), "Shops")
        w.storefront(0.1, w.L - 0.1, 40.05, doors)
    for y0, y1 in [(-102.8, -94.5), (-68.35, -62.4)]:
        w = Wall("A", (-114.15, y0), (-114.15, y1), "Tower shoulders")
        w.screen(0.44, w.L - 0.6, 35.23, 39.6, 4)
        for z in [41, 44.25, 47.5, 50.75]:
            w.window((y1 - y0) / 2, 2.86, z, 2.54, True)
    w = Wall("A", (-114.3, -4.88), (-79.4, -4.74), "Shop return")
    w.storefront(0.1, w.L - 0.1, 40.1, [8, 23])
    w.screen(26, 34.7, 41.15, 53, 4, 4, 0.46)
    end = Wall("A", (-79.26, -4.72), (-79.26, 9.58), "Corner")
    end.screen(0.2, 13.95, 52.7, 60.2, 7, 2, 0.37)


def cinema():
    w = Wall("B", (-13.2, -4.47), (50.65, -4.68), "Cinema")
    # Pale entry, long band of glass and an implied lobby backing. No interior seating.
    w.storefront(0.06, 46.8, 40.69, [])
    w.elem("Lobby", 0.06, 1.09, 34.91, 40.95, 0.52)
    w.elem("Lobby", 1.2, 8.2, 35.04, 39.63, 0.225, 0.18)
    for u in [2.65, 4.0, 6.65, 7.98]:
        w.elem("Frame", u - 0.04, u + 0.04, 35.06, 39.77, 0.32)
    w.door(4.55, 35.19, 0.45)
    w.elem("Iron", 2.12, 7.86, 37.93, 38.98, 0.72)
    # Facade bays above the street project from the face. No opaque plane across the B recess.
    for x in [-6.7, 6.1, 18.9]:
        u = x + 13.2
        w.screen(u - 1.38, u + 1.38, 41.43, 54.48, 3, 4, 0.75)
        for z in np.linspace(41.45, 54.5, 5):
            w.elem("Trim", u - 1.48, u + 1.48, z - 0.15, z + 0.11, 0.98)
    w = Wall("B", (-23.94, -5.34), (-13.32, -5.34), "Upper link")
    w.screen(0.54, 9.65, 44.6, 54.37, 6, 3, 0.23)
    w.elem("Trim", 0, 10.55, 44.1, 44.65, 0.36)
    w.elem("Glazing", 0.5, 9.3, 42.04, 44.12, -1.6, -1.76)
    for z in (44.55, 47.8, 51.1):
        w.elem("Trim", 0.44, 9.7, z, z + 0.11, 0.93)
    rear = Wall("B", (-23.5, 6.1), (-14.7, 6.1), "Recess")
    rear.screen(0.08, 8.75, 35, 41.8, 5, 2, 0.09)
    rear.door(4.4, 35.27)
    w = Wall("B", (-52, -4.42), (-24.1, -4.5), "Corner shops")
    w.storefront(0.18, w.L - 0.16, 40.6, [6.3, 17.6, 24.3])
    w.screen(6.77, 21.02, 52.92, 61, 7, 2, 0.33)
    for k, x1, x2, y in [("B", 33.8, 50.58, -4.69), ("C", 86.58, 103.4, -5.62)]:
        w = Wall(k, (x1, y), (x2, y), "Corner frame")
        w.screen(0.04, w.L, 40.95, 48.02, 8, 2, 0.53)
        for z in (40.82, 48.1):
            w.elem("Stone", -0.3, w.L + 0.35, z - 0.25, z + 0.29, 1.37)
        for u in (0, w.L):
            w.elem("Stone", u - 0.29, u + 0.29, 40.59, 48.39, 1.36)
        w.screen(0.05, w.L - 0.05, 36.15, 40.56, 9, d=0.3)
    w = Wall("C", (103.65, -5.62), (151.5, -5.62), "Frontage")
    w.storefront(0.08, w.L - 0.25, 40.96, [6, 26, 39.2])
    w = Wall("C", (160.05, -5.62), (189.02, -5.62), "East corner")
    w.storefront(0.3, w.L - 0.27, 41.08, [4.4, 16.4])
    w = Wall("C", (151.5, -5.62), (160.05, -5.62), "Street opening")
    w.screen(0, 8.55, 42.04, 54.56, 5, 4, 0.06)
    w.elem("Trim", 0, 8.55, 41.55, 42.08, 0.55)
    for x in [152, 159.4]:
        rod(w.name, "Frame", (x, -5.3, 36.9), (x, -5.3, 41.62), 0.24, 12)


def courts():
    for k, x, n in [("B", 50.62, 1), ("C", 86.27, -1)]:
        for face in [n, -n]:
            xx = x if face == n else (38.8 if k == "B" else 98)
            for a, b in [(10, 29.59), (37.22, 39.25)]:
                w = Wall(k, (xx, a if face > 0 else b), (xx, b if face > 0 else a), "Garden glass")
                w.screen(0.05, w.L - 0.05, 36.13, 40.48, max(1, round(w.L / 1.35)), d=0.21)
                if b > 27 and a == 10:
                    w.door(12.7 if face > 0 else 6.9, 36.5, 0.42)
            w = Wall(k, (xx, 29.6 if face > 0 else 37.2), (xx, 37.2 if face > 0 else 29.6), "Portal")
            w.screen(0.38, 7.22, 41.34, 47.32, 9, 2, 0.26)
        for u in np.arange(min(x, xx) + 0.28, max(x, xx), 0.39):
            cuboid(
                "Facade " + k + " / Passage ceiling", "Frame", u, 29.63, 40.43, u + 0.07, 37.16, 40.53
            )
    for k, x1, x2 in [("B", -30.65, 38.6), ("C", 98.3, 167.4)]:
        w = Wall(k, (x2, 9.9), (x1, 9.65 if k == "B" else 9.81), "Court access")
        w.screen(1.2, 12, 36 if k == "B" else 37, 40.7, 7, d=0.38)
        w.door(6.6, Z(x2 - 6.6, 10) + 0.05, 0.51)
    w = Wall("D", (26.3, 83.15), (51.9, 83.2), "Service doors")
    for u in [4, 11, 18]:
        w.elem("Stone", u - 2.5, u + 2.5, 36.2, 40.8)


if __name__ == "__main__":
    masses()
    windows()
    clock()
    cinema()
    courts()
    dump("housing")
