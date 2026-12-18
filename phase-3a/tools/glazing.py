"""Building B joinery. Dimensions in metres, interpreted from the reference register."""

from itertools import pairwise
from random import Random

import numpy as np
import shapely as sh
from surfaces import BASE, COURSE, TOP
from terrain import Z, beam, meshes, panel, rod

SILVER = "B_Silver"
RUBBER = "B_Gasket"
CAP = "B_Cap"
GLASS = "B_ResidentialGlass"
CLEAR = "B_ShopGlass"
openings = []


def sheet(w, mat, a, b, z, t, d):
    panel(w.name, mat, [w.pt(a, d, z), w.pt(b, d, z), w.pt(b, d, t), w.pt(a, d, t)])


def recess(w, a, b, z, t, depth=0.4):
    openings.append((w.p + (a + b) / 2 * w.u, w.u, (b - a) / 2, z, t, depth))
    # Four returns from the finish edge to the shadow box. Keep a backing
    # in the mass layer so toggling off the facades never exposes a hollow roof.
    corners = [(a, z), (b, z), (b, t), (a, t), (a, z)]
    for (x, y), (u, v) in pairwise(corners):
        panel(
            w.name, "Reveal", [w.pt(x, 0, y), w.pt(u, 0, v), w.pt(u, -depth, v), w.pt(x, -depth, y)]
        )
    sheet(w, "B_Shadow", a, b, z, t, -depth + 0.02)


def cut_openings():
    # Project openings onto each actual GIS segment. Some span a split between
    # two roof heights. Clip against both pieces before triangulating in (u,z).
    coverage = np.zeros(len(openings))
    for group, slots in meshes.items():
        if not group.startswith("Mass B / "):
            continue
        backing = "Stone" if group.startswith("Mass B / Garden") else "Chalk"
        for mat, (verts, faces) in list(slots.items()):
            keep = slots[mat][1] = []
            for f in faces:
                if len(f) != 4:
                    keep.append(f)
                    continue
                start, end, high, _ = (verts[i] for i in f)
                origin = np.array(start[:2])
                direction = np.array(end[:2]) - origin
                length = np.linalg.norm(direction)
                direction /= length
                normal = np.array([direction[1], -direction[0]])
                face = sh.box(0, start[2], length, high[2])
                holes = []
                for i, (center, tangent, half, z, t, depth) in enumerate(openings):
                    if z >= high[2] or t <= start[2] or tangent @ direction < 0.9999:
                        continue
                    diff = center - origin
                    u = diff @ direction
                    if u + half <= 0 or u - half >= length or abs(diff @ normal) > 0.025:
                        continue
                    l, r, lo, hi = (
                        max(0, u - half),
                        min(length, u + half),
                        max(z, start[2]),
                        min(t, high[2]),
                    )
                    holes.append(sh.box(l, lo, r, hi))
                    coverage[i] += (r - l) * (hi - lo)
                    panel(
                        group,
                        backing,
                        [
                            (*list(origin + direction * x - normal * depth), y)
                            for x, y in [(l, lo), (r, lo), (r, hi), (l, hi)]
                        ],
                    )
                if not holes:
                    keep.append(f)
                    continue
                remainder = face - sh.union_all(holes)
                assert abs(remainder.area + sum(h.area for h in holes) - face.area) < 1e-5, (
                    "Overlapping frames"
                )
                for tri in sh.get_parts(sh.constrained_delaunay_triangles(remainder)):
                    panel(
                        group,
                        mat,
                        [
                            (*list(origin + direction * x), y)
                            for x, y in sh.orient_polygons(tri).exterior.coords[:3]
                        ],
                    )
    for opening, area in zip(openings, coverage):
        _, _, half, z, t, _ = opening
        assert abs(2 * half * (t - z) - area) < 0.001, (opening, area)
    print(len(openings), "recesses checked against the B envelope")


def frame(w, a, b, z, t, d, posts=(), rails=(), width=0.055, metal=SILVER):
    # Projecting snap caps with the black seal visible along either edge.
    h = width / 2
    for x in [a + h, *posts, b - h]:
        sheet(w, RUBBER, x - h - 0.011, x + h + 0.011, z, t, d + 0.007)
        w.elem(metal, x - h, x + h, z, t, d + 0.048, d - 0.048)
    for y in [z + h, *rails, t - h]:
        sheet(w, RUBBER, a, b, y - h - 0.011, y + h + 0.011, d + 0.008)
        w.elem(metal, a, b, y - h, y + h, d + 0.052, d - 0.045)


def vent(w, a, b, z, d):
    sheet(w, RUBBER, a, b, z + 0.34, z + 0.431, d + 0.009)
    w.elem(SILVER, a, b, z + 0.352, z + 0.419, d + 0.063, d - 0.035)
    w.elem(CAP, a + 0.034, b - 0.034, z + 0.09, z + 0.114, d + 0.056, d + 0.014)


def blind(w, a, b, z, t, d):
    # Consistent shade positions across a single sash, varied independently by opening.
    x, y, _ = w.pt(a, 0, t)
    rng = Random(round(x * 91) + round(y * 1019) + round(t * 503))
    drop = rng.choice([0, 0.03, 0.08, 0.17, 0.25, 0.35, 0.51, 0.74, 1])
    if not drop:
        return
    bottom = t - (t - z) * drop
    sheet(w, rng.choice(["B_Blind", "B_Linen"]), a, b, bottom, t, d)
    sheet(w, "B_ShadeEdge", a, b, bottom, bottom + 0.026, d + 0.004)
    for h in np.arange(bottom + 0.046, t - 0.01, 0.044):
        sheet(w, "B_ShadeEdge", a, b, h, h + 0.006, d + 0.002)


def residence(w, u, width, z, height, wide):
    a, b, t = u - width / 2, u + width / 2, z + height
    d = -0.114
    recess(w, a, b, z, t)
    blind(w, a, b, z, t, -0.227)
    sheet(w, GLASS, a, b, z, t, d)
    posts = [a + width * i for i in ([0.355, 0.766] if wide else [0.65])]
    if wide and w.pt(u, 0, 0)[1] < -4:
        # K5 shows the vent beneath the broad middle pane.
        posts = [a + width * 0.219, a + width * 0.777]
    frame(w, a, b, z, t, d, posts)
    if wide and w.pt(u, 0, 0)[1] < -4:
        vent(w, *posts, z, d)
    else:
        vent(w, a, posts[-1], z, d)
    w.elem(CAP, a - 0.039, b + 0.039, z - 0.058, z + 0.012, 0.091, d - 0.05)
    w.elem(RUBBER, a, b, t - 0.022, t, 0.002, d - 0.02)


def portal(w):
    # G1/G5. Four paired groups with narrow fixed lights between the broad ones.
    widths = [0.85, 0.44, 0.44, 0.85, 0.85, 0.44, 0.44, 0.85]
    gap = (w.L - 0.72 - sum(widths)) / 7
    a = 0.36
    z, t = BASE + 3 * COURSE, TOP - 3 * COURSE
    lo, hi = z + 4.8 * COURSE, t - 4 * COURSE
    for width in widths:
        b = a + width
        recess(w, a, b, z, t)
        frame(w, a, b, z, t, -0.09, rails=[lo, hi], width=0.047)
        w.elem("B_Spandrel", a, b, lo, hi, -0.095, -0.139)
        for bottom, top in [(z, lo), (hi, t)]:
            blind(w, a, b, bottom, top, -0.2)
            sheet(w, GLASS, a, b, bottom, top, -0.09)
            if width > 0.5:
                vent(w, a, b, bottom, -0.09)
        a = b + gap


def bays(w, Wall):
    # K4. Narrow glazed returns, opaque inter-floor panels, shallow metal brows.
    for x in [-6.7, 6.1, 18.9]:
        u = x + 13.2
        a, b = u - 1.38, u + 1.38
        depth = 0.78
        left = Wall("B", w.pt(a, 0, 0)[:2], w.pt(a, depth, 0)[:2], "Bay returns")
        right = Wall("B", w.pt(b, depth, 0)[:2], w.pt(b, 0, 0)[:2], "Bay returns")
        for side, l, r, d in [(w, a, b, depth), (left, 0, depth, 0), (right, 0, depth, 0)]:
            front = side == w
            split = [u] if front else []
            sheet(side, "B_Shadow", l, r, 41.35, 54.21, d - (0.32 if front else 0.09))
            for i in range(4):
                z = 41.88 + 3.22 * i
                t = z + 2.19
                sheet(side, GLASS, l, r, z, t, d)
                if front:
                    blind(side, l, u, z, t, d - 0.194)
                    blind(side, u, r, z, t, d - 0.194)
                frame(side, l, r, z, t, d, split)
                vent(side, l, u if front else r, z, d)
                top = t + (1.03 if i < 3 else 0.49)
                side.elem("B_Spandrel" if i < 3 else CAP, l, r, t, top, d - 0.006, d - 0.081)
                for p in (l + 0.026, *split, r - 0.026):
                    side.elem(SILVER, p - 0.026, p + 0.026, t, top, d + 0.048, d - 0.02)
            side.elem(CAP, l, r, 41.35, 41.88, d, d - 0.071)
        w.elem(CAP, a, b, 41.32, 41.39, 0.81)
        w.elem(CAP, a, b, 54.21, 54.29, 0.86)
        for i in range(3):
            z = 44.09 + 3.22 * i
            w.elem(CAP, a - 0.115, b + 0.115, z - 0.028, z + 0.037, 1.08)
            w.elem(RUBBER, a, b, z - 0.058, z - 0.028, 0.985, 0.79)


def entrance(w, u, z, d, cinema):
    finish = "B_Door" if cinema else CAP
    t = z + 2.57
    for x in (u - 1.065, u, u + 1.065):
        w.elem(finish, x - 0.077, x + 0.077, z, t, d + 0.075, d - 0.05)
    for low, high in [(z, z + 0.19), (t - 0.14, t)]:
        w.elem(finish, u - 1.14, u + 1.14, low, high, d + 0.08, d - 0.049)
    for sign in (-1, 1):
        x = u + sign * 0.164
        for y in (z + 0.9, z + 1.45):
            rod(w.name, SILVER, w.pt(x, d, y), w.pt(x, d + 0.179, y), 0.022)
        rod(w.name, CAP, w.pt(x, d + 0.18, z + 0.88), w.pt(x, d + 0.18, z + 1.47), 0.025)


def storefront(w, a, b, t, doors=(), cinema=False, awning=False, d=0.212):
    # Keep the transom and jambs aligned with the door pairs. The glazed
    # public rooms have a ceiling, a low plinth and shaded depth, no furnishings.
    z = min(Z(*w.pt(i, 0, 0)[:2]) for i in (a, b)) - 0.26
    threshold = Z(*w.pt(doors[0], 0, 0)[:2]) + 0.045 if doors else z + 0.27
    transom = threshold + 2.67 if doors else t - 1.13
    if cinema:
        transom = 37.84 if doors else 39.36
    sheet(w, CLEAR, a, b, z, t, d)
    bg = d - 0.168
    w.elem("B_Shadow", a, b, z, t, bg, bg - 0.046)
    if cinema:
        sheet(w, "Lobby", a, b, transom, t, bg + 0.014)
    stops = [a]
    for u in doors:
        stops.extend([u - 1.108, u + 1.108])
    stops.append(b)
    posts = []
    for i, (l, r) in enumerate(pairwise(stops)):
        if i % 2:
            entrance(w, (l + r) / 2, threshold, d, cinema)
            continue
        n = max(1, round((r - l) / 1.45))
        grid = np.linspace(l, r, n + 1)
        posts.extend(grid[1:-1])
        posts.extend([p for p in [l, r] if a < p < b])
        for j, (x, y) in enumerate(pairwise(grid)):
            if cinema:
                sheet(w, "B_CinemaRed", x, y, z, 39.42, bg + 0.028)
                sheet(w, "Lobby", x, y, 39.42, t - 0.18, bg + 0.029)
                sheet(w, "B_Warm", x, y, 39.395, 39.446, bg + 0.036)
            else:
                sheet(
                    w,
                    ["B_Lounge", "B_Shadow", "B_Lounge", "B_Wall"][j % 4],
                    x,
                    y,
                    z,
                    t - 0.49,
                    bg + 0.024,
                )
                sheet(w, "B_Warm", x, y, t - 0.49, t, bg + 0.026)
            if j:
                sheet(w, "B_Spandrel", x - 0.04, x + 0.04, z, t, bg + 0.065)
    if cinema and doors:
        # Transom above the sign follows the long run of the other lights.
        w.elem(SILVER, a, b, 39.33, 39.39, d + 0.06, d - 0.06)
        w.elem("B_Shadow", doors[0] - 1.1, doors[0] + 1.1, threshold, transom, bg + 0.056, bg + 0.04)
        w.elem(RUBBER, 2.12, 7.86, 37.97, 38.98, 0.72, d + 0.083)
        # Limit door head rail to the entry itself.
        rails = []
    else:
        rails = [transom]
    frame(w, a, b, z, t, d, posts, rails, 0.063)
    w.elem(CAP, a, b, z, z + 0.31, d + 0.067, d - 0.17)
    if awning:
        # K1 / K4. Blades run parallel to the street above the lettered panes.
        for f in np.arange(0.32, 1.55, 0.16):
            w.elem(CAP, a, b, 39.04, 39.118, f + 0.095, f)
        for u in np.linspace(a + 0.09, b - 0.09, round((b - a) / 2.78) + 1):
            w.elem(SILVER, u - 0.038, u + 0.038, 38.93, 39.07, 1.59, d)
        w.elem(SILVER, a, b, 38.98, 39.117, 1.64, 1.546)
        for u in np.linspace(a + 0.23, b - 0.23, 1 + round((b - a) / 7.65)):
            rod(w.name, SILVER, w.pt(u, 0.445, z), w.pt(u, 0.445, t - 0.055), 0.21, 18)


def curtain(w, a, b, z, t, n, rows, d, corner=False):
    posts = np.linspace(a, b, n + 1)[1:-1]
    levels = np.linspace(z, t, rows + 1)
    if corner:
        # K5. The outer guard runs across the sill in front of the glass.
        # A stair and gallery are legible inside. Their depth is estimated.
        recess(w, a, b, z, t, 4.2)
        gallery(w, a, b, z, t, d)
        posts = [a + 0.7, *posts, b - 0.7]
    else:
        back = d - 0.235
        w.elem("B_Lounge", a, b, z, t, back, back - 0.052)
        for lo, hi in pairwise(levels):
            sheet(w, "B_Warm", a, b, hi - 0.48, hi, back + 0.064)
            w.elem(CAP, a, b, hi - 0.115, hi, d - 0.045, back)
    sheet(w, CLEAR, a, b, z, t, d)
    frame(w, a, b, z, t, d, posts, levels[1:-1], 0.063)


def gallery(w, a, b, z, t, d):
    front = 1.19
    for x in np.linspace(a + 0.04, b - 0.04, 14):
        w.elem(SILVER, x - 0.019, x + 0.019, z, z + 1.02, front, front - 0.044)
    w.elem(CAP, a, b, z + 0.997, z + 1.044, front + 0.008, front - 0.052)
    for y in np.linspace(z + 0.15, z + 0.85, 6):
        sheet(w, "Steel", a, b, y, y + 0.012, front - 0.027)
    # A neutral perimeter and recessed ceiling with small downlights.
    w.elem("B_Plaster", a, b, z, t, -4.09, -4.16)
    w.elem("B_Wall", a, b, t - 0.144, t, d - 0.018, -4.09)
    w.elem("B_Wall", a, b, z, z + 0.078, d, -4.09)
    for x in [a, b - 0.12]:
        w.elem("B_Plaster", x, x + 0.12, z, t, d - 0.07, -4.12)
    for x in np.linspace(a + 1, b - 1, 7):
        for depth in (-1.0, -3.12):
            rod(w.name, "B_Lamp", w.pt(x, depth, t - 0.166), w.pt(x, depth, t - 0.14), 0.084, 12)
    mid = (z + t) / 2
    landing = b - 5.96
    w.elem("B_Warm", a, landing, mid - 0.32, mid, -2.02, -4.1)
    for x in np.linspace(a + 0.14, landing, 10):
        w.elem(SILVER, x - 0.019, x + 0.019, mid, mid + 1.02, -1.95, -2)
    w.elem(SILVER, a, landing, mid + 0.99, mid + 1.032, -1.933, -2.001)
    for i in range(18):
        x = landing + 0.309 * i
        h = mid - (mid - z - 0.078) * (i + 1) / 18
        w.elem("B_Plaster", x, x + 0.31, h - 0.151, h, -2, -3.51)
        if i % 3 == 0:
            w.elem(SILVER, x - 0.018, x + 0.018, h, h + 1.17, -1.934, -2.03)
    for offset, mat, width in [(1.015, SILVER, 0.045), (-0.18, "B_Warm", 0.23)]:
        beam(
            w.name,
            mat,
            w.pt(landing, -1.95, mid + offset),
            w.pt(landing + 0.309 * 18, -1.95, z + 0.078 + offset),
            width,
        )
    for x in (a + 1.5, landing - 0.43):
        w.elem("B_Wall", x, x + 0.197, z, t, -1.62, -1.84)


def street(Wall):
    w = Wall("B", (-13.2, -4.47), (50.65, -4.68), "Cinema")
    w.elem("Lobby", 0.055, 1.09, 34.91, 40.95, 0.52)
    storefront(w, 1.095, 46.8, 40.68, [4.55], True, True)
    storefront(w, 46.8, w.L + 0.22, BASE, cinema=True)
    rod(w.name, SILVER, w.pt(w.L - 0.41, 0.38, 35.5), w.pt(w.L - 0.41, 0.38, BASE), 0.237, 20)
    side = Wall("B", (50.64, -4.68), (50.81, 9.96), "Cinema return")
    storefront(side, -0.19, 6.68, BASE)
    storefront(side, 10.44, side.L - 0.03, BASE)
    bays(Wall("B", (-13.2, -4.47), (50.65, -4.68), "Projecting bays"), Wall)
    w = Wall("B", (-23.94, -5.34), (-13.32, -5.34), "Upper link")
    curtain(w, 0.54, 9.65, 44.6, 54.37, 6, 3, 0.34)
    w.elem(CAP, 0, 10.55, 44.1, 44.65, 0.39)
    curtain(w, 0.54, 9.65, 42.04, 44.12, 6, 1, 0.34)
    for z in (44.55, 47.8, 51.1):
        w.elem(CAP, 0.44, 9.7, z, z + 0.094, 0.93)
    rear = Wall("B", (-23.5, 6.1), (-14.7, 6.1), "Recess")
    storefront(rear, 0.08, 8.75, 41.8, [4.4])
    w = Wall("B", (-52, -4.42), (-24.1, -4.5), "Corner shops")
    storefront(w, 0.18, w.L - 0.16, 40.6, [6.3, 17.6, 24.3], awning=True)
    curtain(w, 6.77, 21.02, 52.92, 61, 8, 2, 0.343)
