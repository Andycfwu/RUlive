from mesh import *


def word(w, x, y, d, scale):
    # x runs to viewer's left
    glyphs = {
        "T": [(0, 6, 5, 7), (2, 0, 3, 6)],
        "I": [(0, 0, 1, 7)],
        "L": [(0, 0, 1, 7), (1, 0, 4, 1)],
        "E": [(0, 0, 1, 7), (1, 0, 4, 1), (1, 3, 4, 4), (1, 6, 4, 7)],
        "5": [(0, 6, 5, 7), (0, 3, 1, 6), (1, 3, 5, 4), (4, 1, 5, 3), (0, 0, 5, 1)],
        "3": [(0, 6, 5, 7), (0, 0, 5, 1), (4, 1, 5, 6), (1, 3, 4, 4)],
    }
    text = "53" if scale < 0.02 else "TILLETT"
    for l in text:
        for a, b, c1, e in glyphs[l]:
            w.bar(
                "Seal" if text == "TILLETT" else "Rail",
                x - c1 * scale,
                x - a * scale,
                y + b * scale,
                y + e * scale,
                d,
                d + 0.018,
            )
        x -= (max(t[2] for t in glyphs[l]) + 2) * scale


def signed(T):
    w = Face(T, "F024", *p[24:26])
    # Psychology contact photo and V8 show continuous paneling to the v25 joint.
    L = w.L

    for y, z in [(39.91, 40.51), (40.53, 41.10), (41.12, 42.61), (42.63, 44.166)]:
        for x, t in (
            [(0, 4.47), (4.94, 5.31), (5.78, L)] if y == 41.12 else [(0, L)]
        ):
            w.bar("Precast", x, t, y, z, -0.31, 0.012)
    for y in [40.51, 41.10, 42.61]:
        w.pane("Reveal", 0, L, y, y + 0.02, -0.037)
    for x in [4.47, 5.31]:
        w.pane("Shade", x, x + 0.47, 41.12, 42.61, -0.249)
        for j in [x, x + 0.435]:
            w.bar("Frame", j, j + 0.035, 41.12, 42.61, -0.26, -0.17)
        w.bar("Coping", x - 0.02, x + 0.49, 41.12, 41.17, -0.28, 0.036)
        w.bar("Seal", x, x + 0.47, 42.55, 42.61, -0.25, -0.179)
    for x in [4.33, 4.55, 4.77, 5, 5.22, 5.44, 5.66, 5.88]:
        w.bar("Panel", x, x + 0.028, 42.64, 44.13, 0.01, 0.044)
    for x in (7.23,7.47,9.12,9.35,L-.16):
        w.bar("Panel",x,x+.03,42.64,44.13,.01,.037)
    w.bar("Panel", 0.35, 0.38, 39.91, 44.13, 0.012, 0.028)
    word(w, 3.64, 40.705, 0.012, 0.029)
    w = Face(T, "F024Base", *p[24:26])
    w.pane("Brick", 1.99, 6.4, 35.8, 39.91, -0.692)
    w.bar("Precast", 0.35, 0.78, 36.21, 39.91, -0.52, -0.08)
    w.bar("Rim", 0.32, 0.81, 39.74, 39.91, -0.535, -0.05)


def clean(T):
    # On the three closure planes preserve the continuous deck or soffit first.
    # Clip the other outward-facing caps to their visible remainder.
    for h, sign, keep in [
        (44.166, 1, "R01"),
        (39.91, -1, "Underside"),
        (54.364, 1, "R02"),
        (40.525, 1, "Edges"),
        (39.91, 1, "TrialPosts"),
    ]:
        taken = sh.Polygon()
        for key in sorted(T.data, key=lambda k: k != keep):
            for mat, faces in list(T.data[key].items()):
                keepers = []
                pieces = []
                for f in faces:
                    a = np.asarray(f)
                    if np.all(abs(a[:, 2] - h) < 1e-7) and sh.Polygon(
                        a[:, :2]
                    ).exterior.is_ccw == (sign == 1):
                        pieces.append(sh.Polygon(a[:, :2]))
                    else:
                        keepers.append(f)
                if not pieces:
                    continue
                geom = sh.union_all(pieces)
                T.data[key][mat] = keepers
                T.flat(key, mat, geom - taken, h, sign == 1)
                taken = taken | geom
    # Group by finish within remaining reserve walls. Keep facade source ranges.
    for key in list(T.data):
        if key.endswith("_Reserve"):
            for m, tris in T.data.pop(key).items():
                T.data["UnresolvedFaces"][m].extend(tris)
