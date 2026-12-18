from mesh import *
import sys

detail = "block" not in sys.argv
T = Mesh()
# High edge follows mapped corners and stops at the SW edge of the R02 cluster
q = np.array([16.27, -29.02])
r = np.array([-0.52, -28.7])
high = sh.Polygon([*p[25:27], p[0], p[1], q, r])
low = P - high


# Hold back the lower envelope below projecting edges for inspection
def reserve(i, off):
    w = Face(T, "", *p[i : i + 2])
    start = -0.2
    return sh.Polygon(
        [
            w.pt(x, d)
            for x, d in [(start, 2), (w.L + 0.2, 2), (w.L + 0.2, -off), (start, -off)]
        ]
    )


# Offset intersecting ground lines at the SE jogs, with clean mitred returns.
groundring = p.copy()
depth = {9: 1.2, 10: 1.10, 11: 0.55, 14: 0.36}
for j in [9, 10, 11, 12, 14, 15]:
    edges = [Face(T, "", *p[k : k + 2]) for k in [j - 1, j]]
    normal = np.stack([w.n for w in edges])
    groundring[j] -= np.linalg.solve(normal, [depth.get(k, 0.0) for k in [j - 1, j]])
base = (sh.Polygon(groundring) & P) - sh.union_all(
    [
        reserve(j, o)
        for j, o in [
            (26, 2.2),
            (25, 1.65),
            (0, 1.65),
            (23, 1.95),
            (24, 0.70),
            (1, 0.83),
        ]
    ]
)
# Transition between the shallow undercuts without adding a slot at v4 or v7.
# Ends return to the mapped corners. The last part of F007 is extrapolated.
for start, a, b in [(3, 0.35, 0.55), (6, 0.45, 0.56)]:
    a0, a1, a2 = p[start : start + 3]
    t = (a2 - a0) / np.linalg.norm(a2 - a0)
    n = np.array([-t[1], t[0]])
    a0 = a0 - 0.09 * t
    if start == 6:
        a2 = a2 + 0.09 * t
    rim = sh.Polygon([a0 + n, a1 + n, a2 + n, a2 - n * b, a1 - n * b, a0 - n * a])
    base = base - rim
base = base.simplify(0.001)
assert base.is_valid and base.geom_type == "Polygon"
T.sides("GroundReserve", "Recess", base, 34.72, 39.91)
T.flat("Underside", "Soffit", P - base, 39.91, False)
# Short upper extent only above intersection with the low body
T.flat("R02", "Roof", high, 54.364)
T.flat("R01", "Membrane", low, 44.166)
for a, b in [(p[1], q), (q, r), (r, p[25])]:
    w = Face(T, "Junction", a, b)
    w.pane("Unresolved", 0, w.L, 44.166, 54.364, 0)


def cap(w, h):
    w.bar("Coping", 0, w.L, h - 0.035, h + 0.19, -0.17, 0.015)
    w.bar("Rim", 0, w.L, h + 0.19, h + 0.234, -0.18, 0.035)


for i in range(27):
    w = Face(T, "F%03d_Reserve" % i, *p[i : i + 2])
    h = 54.364 if i in (25, 26, 0) else 44.166
    if detail:
        cap(w, h)
    if detail and i in (24, 25, 26):
        continue
    w.pane("Unresolved", 0, w.L, 39.91, h, 0)
    if detail:
        w.bar("Seal", 0, w.L, 40.525, 40.56, 0.002, 0.012)
        w.bar("Precast", 0, w.L, 39.91, 40.525, 0, 0.032)
        for z in np.arange(43.83, h - 0.2, 3.45):
            w.pane("Reveal", 0, w.L, z, z + 0.029, 0.004)


def plant(tag, x, y, X, Y, z, deck=44.166):
    T.solid(tag, "Plant", sh.box(x, y, X, Y), deck, z, "Roof")


plant("R03", 49.05, -29.42, 61.48, -17.3, 45.958)
outer = sh.box(12.43, -46.63, 24.05, -34.81)
inner = sh.box(14.41, -44.81, 22.0, -36.78)
T.solid("R04", "Plant", outer - inner, 44.166, 47.425, "Coping")
T.solid("R05", "Roof", inner, 44.166, 45.796)
plant("R06", 4.57, -12.38, 11.95, -6.58, 58.944, 54.364)
plant("R07", 4.76, -22.52, 11.2, -15.85, 58.674, 54.364)
if detail:
    from details import add

    add(T, p)
    from revision import signed, clean
    from roofs import secondary

    signed(T)
    secondary(T)
    clean(T)
T.write("model.glb" if detail else "studies/block.glb")
if not detail:
    tin = np.load(".work/tin.npz")
    G = Mesh()
    G.data["ObservedCells"]["Tin"] = tin["v"][tin["f"]].tolist()
    G.write("studies/ground.glb", "Preview")

# A stress test for the deep L of class 2 samples under R11. Replace only
# the reserve and underside, never add the alternative to both skins.
if detail:
    pocket = base - sh.box(67.18, -29.9, 73.33, -22.3)
    assert pocket.is_valid and pocket.geom_type == "Polygon"
    variant = Mesh()
    variant.sides("GroundReserve", "Recess", pocket, 34.72, 39.91)
    variant.flat("Underside", "Soffit", P - pocket, 39.91, False)
    variant.write("studies/Pocket.glb", "Study")
