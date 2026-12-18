from patches import *
import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

offset = np.array([155385, 187395])
x = V - offset
ink = "#153445"
soft = "#788795"
gold = "#cb6927"
teal = "#057d71"
blue = "#304dae"
paper = "#faf9f4"


def fig(title, sub):
    f = plt.figure(figsize=(10, 10), facecolor=paper)
    a = f.add_axes([0.04, 0.085, 0.92, 0.785])
    a.axis("off")
    a.set_aspect("equal")
    a.set_xlim(-12, 117)
    a.set_ylim(-13, 106)
    f.text(0.085, 0.94, title, fontsize=21, weight="bold", color=ink)
    f.text(0.085, 0.902, sub, fontsize=11, color=ink)
    a.fill(*x.T, color="#e9eeeb")
    a.plot(*x.T, color=ink, lw=1)
    a.annotate(
        "N",
        xy=(102, 92),
        xytext=(102, 82),
        ha="center",
        color=ink,
        arrowprops={"arrowstyle": "-|>", "color": ink},
    )
    a.plot([0, 20], [-5, -5], lw=2, color=ink)
    a.text(10, -3, "20 m", ha="center", color=ink)
    return f, a


def finish(f, a, tag, items):
    a.legend(
        handles=[Line2D([0], [0], color=b, lw=4, label=k) for k, b in items],
        loc="lower center",
        bbox_to_anchor=(0.5, -0.066),
        ncol=4,
        frameon=False,
        fontsize=10,
    )
    f.savefig("previews/" + tag + ".png", dpi=165)
    plt.close(f)


L = np.linalg.norm(np.diff(V, axis=0), axis=1)
pitch = (L[26] - 0.56) / 5


def segment(j, u, v):
    return x[j] + np.outer([u, v], (x[j + 1] - x[j]) / L[j])


records = []
for level in ["Ground", "Upper"]:
    colors = {"observed": teal, "estimated": gold, "unknown": soft}
    f, a = fig(
        "Tillett   /   " + level + " wall evidence",
        "4146    •    Numbers give face IDs. Color records visible cues, even if only part of one tier is seen.",
    )
    totals = dict.fromkeys(colors, 0.0)
    for j, l in enumerate(L):
        runs = [(l, "unknown")]
        if level == "Ground":
            if j in (0, 1, 3, 4, 6, 7, 9, 10, 11, 14, 23, 25, 26):
                runs = [(l, "estimated")]
            if j == 24:
                runs = [(0.35, "estimated"), (6.4, "observed"), (l, "unknown")]
        else:
            if j == 24:
                runs = [
                    (1.8, "estimated"),
                    (5.9, "observed"),
                    (7.18, "estimated"),
                    (l, "unknown"),
                ]
            if j == 25:
                runs = [
                    (l - 3 * pitch - 0.28, "unknown"),
                    (l - 2 * pitch - 0.28, "estimated"),
                    (l, "observed"),
                ]
            if j == 26:
                runs = [(l, "observed")]
        u = 0
        for v1, t in runs:
            a.plot(*segment(j, u, v1).T, lw=6, color=colors[t], solid_capstyle="butt")
            totals[t] += v1 - u
            records.append(
                [level, "F%03d" % j, round(u, 4), round(v1, 4), round(v1 - u, 4), t]
            )
            u = v1
        d = (x[j + 1] - x[j]) / l
        n = np.array([-d[1], d[0]])
        loc = (x[j + 1] + x[j]) / 2 + n * 4
        loc = {
            0: (62, 79),
            1: (46, 62),
            2: (49, 77),
            3: (63, 73),
            4: (70, 65),
            5: (74, 69),
            6: (81, 65),
            8: (85, 42),
            9: (105, 42),
            10: (103, 34),
            11: (108, 29),
            13: (87, 18),
            14: (83, 13),
            15: (88, -5),
            16: (78, 0),
            17: (69, 11),
            18: (65, 1),
            20: (31, 23),
            21: (25, 29),
            24: (29, 89),
            25: (37, 92),
        }.get(j, loc)
        a.annotate(
            "%03d" % j,
            (x[j + 1] + x[j]) / 2,
            loc,
            ha="center",
            va="center",
            fontsize=9,
            color=ink,
            arrowprops={"arrowstyle": "-", "lw": 0.65, "color": ink},
        )
    a.scatter(*x.T, color=paper, s=5, zorder=3)
    for z, y, s in [
        (5, 82, "CARR"),
        (73, 94, "TOWERS"),
        (91, 75, "LUCY STONE"),
        (14, 15, "PARKING"),
    ]:
        a.text(z, y, s, fontsize=10, color=soft)
    a.text(32, 52, "334.67 m   /   perimeter", fontsize=12, weight="bold", color=ink)
    for i, (label, v1) in enumerate(totals.items()):
        a.text(
            32,
            46 - 4 * i,
            "%6.2f m   %s" % (v1, label),
            color=colors[label],
            fontsize=11,
        )
    print(level, totals)
    finish(
        f,
        a,
        level,
        [
            ("Observed feature", teal),
            ("Estimated extent or setback", gold),
            ("No located pattern", soft),
        ],
    )
save(
    "coverage.csv", "level face station_from_m station_to_m length_m evidence", records
)
f, a = fig(
    "Carr   /   two entrance hypotheses",
    "Both NW alternatives are provisional. Lettering on the NE return does not locate the threshold.",
)
a.set_xlim(-10, 70)
a.set_ylim(44, 104)
for j in [23, 24, 25, 26, 0, 1]:
    a.scatter(*x[j], s=15, color=ink)
    a.text(*(x[j] + [1, 1]), "v" + str(j), color=ink)
for j in [23, 25]:
    rc = [r for r in rows("controls.csv") if r["group"] == "F0%d hypothetical" % j]
    pts = np.array([[r["E"], r["N"]] for r in rc], float) - offset
    d = (x[j + 1] - x[j]) / L[j]
    n = np.array([-d[1], d[0]])
    a.plot(*pts[1:3].T, color=gold, lw=6)
    a.annotate(
        "",
        pts[0],
        pts[0] + n * 9,
        arrowprops=dict(color=gold, arrowstyle="-|>", lw=1.7),
    )
    a.scatter(*pts[3], marker="s", color=gold)
    a.text(
        *(pts[0] + [4, -4]),
        "F0%d    /    %s" % (j, "A   +21.40 m" if j == 23 else "B   +4.05 m"),
        color=gold,
        weight="bold"
    )
a.plot(*segment(24, 1.8, 5.9).T, color=teal, lw=6)
a.annotate(
    "F024    /    sign + slots",
    segment(24, 3, 4)[0],
    (14, 97),
    ha="center",
    color=teal,
    arrowprops=dict(arrowstyle="-", color=teal),
)
a.annotate(
    "Towers walk",
    x[26] + [2, -3],
    (60, 99),
    color=ink,
    arrowprops=dict(arrowstyle="->", color=ink),
)
a.text(3, 69, "Carr", color=ink)
a.text(
    21,
    57,
    "A    Grade transition unresolved\nB    H36.430 trial only\nSquares mark landing probes",
    color=ink,
    linespacing=1.6,
)
a.annotate(
    "N",
    xy=(63, 66),
    xytext=(63, 60),
    ha="center",
    arrowprops=dict(arrowstyle="-|>"),
    color=ink,
)
a.plot([2, 12], [48, 48], color=ink, lw=2)
a.text(7, 50, "10 m", ha="center")
finish(
    f, a, "EntryPlan", [("Door test", gold), ("Observed band", teal), ("GIS ring", ink)]
)
f, a = fig(
    "Tillett   /   roof fit",
    "North up    •    Dots are 0.5 m survey cells. Fine outlines follow exported roof pieces. Dashed lines are tile limits.",
)
for j in rows(M / "seams.csv"):
    if j["patch"] == "R01":
        if j["axis"] == "E":
            a.axvline(float(j["cut"]) - offset[0], color=soft, lw=0.7, ls="--")
        else:
            a.axhline(float(j["cut"]) - offset[1], color=soft, lw=0.7, ls="--")
for j in range(1, 24):
    code = "R%02d" % j
    pts = en(c[codes == code, :2]) - offset
    k = "RUL_TILLETT_" + code
    color = teal if k in m else gold if "Study_" + code in extra else blue
    if j < 3:
        color = soft
    a.scatter(
        *pts.T,
        s=2 if j < 3 else 4,
        color=color,
        alpha=0.33 if j < 3 else 0.76,
        edgecolors="none"
    )
    if color != blue:
        h = hull(m[k] if k in m else extra["Study_" + code])
        for part in sh.get_parts(h):
            for line in sh.get_parts(part.boundary):
                a.plot(*(np.array(line.coords) - offset).T, lw=1, color=color)
    target = pts[np.argmin(np.linalg.norm(pts - pts.mean(0), axis=1))]
    loc = {
        1: (60, 51),
        2: (38, 84),
        3: (79, 55),
        4: (47, 54),
        5: (31, 58),
        6: (50, 99),
        7: (31, 74),
        8: (63, 13),
        9: (45, 7),
        10: (43, 31),
        11: (104, 31),
        12: (32, 29),
        13: (69, 47),
        14: (82, -2),
        15: (67, 87),
        16: (47, 19),
        17: (57, 70),
        18: (21, 39),
        19: (59, 62),
        20: (76, 28),
        21: (52, 50),
        22: (88, 48),
        23: (29, 42),
    }[j]
    a.annotate(
        code,
        target,
        loc,
        color=ink,
        ha="center",
        va="center",
        fontsize=9,
        bbox=dict(fc=paper, ec="none", pad=1),
        arrowprops=dict(arrowstyle="-", lw=0.75, color=ink),
    )
a.plot(*x.T, lw=1.2, color=ink)
finish(
    f,
    a,
    "RoofPlan",
    [("GIS", ink), ("Main rises", teal), ("Study", gold), ("Deferred", blue)],
)
