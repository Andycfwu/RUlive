from model import *
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(10, 10))


def path(shp, color, lw=1):
    for piece in sh.get_parts(shp):
        for ring in [piece.exterior, *piece.interiors]:
            a = en(ring.coords) - [155000, 187000]
            ax.plot(*a.T, color=color, lw=lw)


for j, color in [
    (1, "#bcc7ce"),
    (2, "#3a8990"),
    (3, "#eeb849"),
    (4, "#df7456"),
    (5, "#b0bd9b"),
    (6, "#193c4a"),
    (7, "#193c4a"),
]:
    a = c[codes == "R%02d" % j]
    ax.scatter(
        *(en(a[:, :2]) - [155000, 187000]).T,
        c=color,
        s=5,
        marker="s",
        label="R%02d" % j
    )
xy = np.load(".work/projection.npy")
ax.scatter(*(en(xy[:, :2]) - [155000, 187000]).T, c="#ab6743", s=4, label="F019 study")
path(P, "#142e3c", 1.5)
path(high, "#13262e")
for name in ["R03", "R04", "R06", "R07"]:
    tri = T.data[name]["Roof" if name != "R04" else "Coping"]
    path(sh.union_all([sh.Polygon(np.array(a)[:, :2]) for a in tri]), "#422d16")
for j in (0, 1, 3, 7, 8, 12, 15, 19, 20, 23, 24, 25, 26):
    x, y = V[j] - [155000, 187000]
    ax.text(
        x,
        y,
        str(j),
        fontsize=9,
        bbox=dict(facecolor="white", edgecolor="none", pad=0.6),
    )
ax.axvline(448.311, ls=":", color="#576d75")
ax.axhline(452.375, ls=":", color="#576d75")
ax.set_aspect("equal")
ax.set_title(
    "4146    /    Tillett Hall        •        Roof fit                                     Grid north ↑",
    loc="left",
    fontsize=16,
    pad=20,
)
ax.set_xlabel(
    "E − 155000 m    ·    EPSG 6526       /       Dotted lines show tile boundaries"
)
ax.set_ylabel("N − 187000 m")
ax.legend(loc="upper right", frameon=False)
fig.text(
    0.12,
    0.04,
    "Rutgers GIS outline and candidate roof edges over USGS 3DEP cells   /   18 April 2023",
)
fig.savefig("previews/Plan.png", dpi=155)
