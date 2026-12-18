from site4146 import *
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
import matplotlib

matplotlib.use("Agg")


def fig(title, axes):
    f, A = plt.subplots(*axes, figsize=(14, 9))
    f.set_facecolor("#faf9f5")
    f.subplots_adjust(
        left=0.075, right=0.963, top=0.85, bottom=0.13, hspace=0.48, wspace=0.26
    )
    f.text(0.075, 0.925, title, fontsize=21, color="#14383c")
    f.text(
        0.075,
        0.882,
        "4146    /    TILLETT HALL                               USGS 3DEP    ·    18 APR 2023                               H    /    NAVD88 METRES",
        fontsize=11,
        color="#456b69",
    )
    for a in A.flat:
        a.set_facecolor("#faf9f5")
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="y", alpha=0.2)
        a.set_axisbelow(True)
    return f, A.flat


def box(a, x, y, w, h, col):
    a.add_patch(Rectangle((x, y), w, h, color=col, lw=0))


def section(a, i, t, width):
    d = p[i + 1] - p[i]
    d /= np.linalg.norm(d)
    vec = c[:, :2] - p[i] - t * d
    x = vec @ [-d[1], d[0]]
    for k, col in [(2, "#197867"), (6, "#284c74")]:
        ok = (abs(vec @ d) < width) & (c[:, 3] == k)
        a.scatter(x[ok], c[ok, 2], c=col, s=12, zorder=4)
    a.axvline(0, ls=":", color="#454b5c", lw=1.2)


def finish(f, path, caption):
    f.text(0.075, 0.043, caption, fontsize=11, color="#344c53")
    f.savefig("previews/" + path + ".png", dpi=145)
    plt.close(f)


f, A = fig("Walking approaches     /     wall to public space", (2, 2))
for a, (i, s, h, d, title) in zip(
    A,
    [
        (23, 21.4, 44.166, 1.95, "Carr  ·  uncertain portico"),
        (26, 1.57, 54.364, 2.2, "Towers  ·  trial post"),
        (1, 3.98, 44.166, 0.83, "Main circle  ·  recess"),
        (10, 2.83, 44.166, 1.10, "SE node  ·  stepped return"),
    ],
):
    box(a, -5, 39.91, 5, h - 39.91, "#c9cac1")
    box(a, -5, 34.72, 5 - d, 5.19, "#dad8d0")
    if i == 26:
        box(a, -1.47, 36.21, 0.56, 3.7, "#b57551")
    section(a, i, s, 1.5)
    a.set(
        xlim=(-5, 7),
        ylim=(34, 46 if i != 26 else 56),
        title=f"F{i:03}   +{s:.2f} m     /     " + title,
    )
    for label, x in [("near_H", 1), ("far_H", 3.5)]:
        station = min(
            [r for r in rows(M / "approaches.csv") if int(r["v1"]) == i],
            key=lambda j: abs(float(j["along_m"]) - s),
        )
        if station[label]:
            a.scatter(x, float(station[label]), marker="D", color="#cb7532", zorder=5)
finish(
    f,
    "Sections",
    "Outward distance (m) from dotted GIS line. Green ground, blue building cells within ±1.5 m. Diamonds show band medians. Grey is provisional.",
)
f, A = fig("F019     /     three possible sections at +16 m", (2, 2))
for a, j in zip(
    A,
    [
        "A    Open canopy",
        "B    Loading platform",
        "C    Enclosed extension",
        "D    Survey cells only",
    ],
):
    if j[0] != "D":
        box(a, -4, 34.72, 4, 44.166 - 34.72, "#cecec5")
        box(a, -0.03, 40.04, 5.51, 0.227, "#ad6239")
        if j[0] == "C":
            box(a, 0, 34.8, 5.4, 5.24, "#dda883")
        else:
            box(a, 4.83, 35.13, 0.33, 4.91, "#c78a5f")
        if j[0] == "B":
            box(a, 0, 35.13, 4.78, 1.35, "#dda883")
    section(a, 19, 16, 2)
    a.set(xlim=(-4, 9), ylim=(34, 45), title=j)
finish(
    f,
    "F019",
    "Outward distance (m). Green and blue cells within ±2 m. Orange is hypothetical. Cells above the projection cannot establish occupancy or supports.",
)
