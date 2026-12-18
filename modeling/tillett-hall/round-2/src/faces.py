"""Ground reserve checks at mid-edge and depth of the exported corner details."""

from patches import *
from plan import raw

prefix = "RUL_TILLETT_"


def outline(mesh):
    walls = real(mesh[prefix + "GroundReserve"])
    edges = []
    for t in walls:
        q = t[t[:, 2] < 35, :2]
        if len(q) == 2:
            edges.append(sh.LineString(q))
    polys = list(sh.get_parts(sh.polygonize(edges)))
    assert len(polys) == 1
    return polys[0]


def glass(doc, mesh, key, j):
    a = next(x for x in doc["meshes"] if x["name"] == prefix + key)
    d = V[j + 1] - V[j]
    d /= np.linalg.norm(d)
    normal = np.array([-d[1], d[0]])
    out = {}
    start = 0
    for prim in a["primitives"]:
        count = doc["accessors"][prim["attributes"]["POSITION"]]["count"] // 3
        tag = doc["materials"][prim["material"]]["name"].removeprefix(prefix)
        depth = (
            real(mesh[a["name"]][start : start + count]).reshape(-1, 3)[:, :2] - V[j]
        ) @ normal
        start += count
        if tag in ["Blind", "Glass", "Glazing", "Shade", "Frame", "Seal"]:
            out[tag] = np.round([depth.min(), depth.max()], 4).tolist()
    return out


q = raw[sh.contains_xy(P, *raw[:, :2].T)]
xy = en(q[:, :2])
report = {}
tab = []
for tag, doc, mesh in [("before", old, prior), ("candidate", data, m)]:
    footprint = outline(mesh)
    n = sh.contains_xy(footprint, *xy.T)
    report[tag] = dict(insideGIS=len(q), insideReserve=int(n.sum()), depths_m={})
    for key, j in [("Cap", 26), ("Return", 25)]:
        result = glass(doc, mesh, key, j)
        if tag == "candidate":
            assert (
                result["Shade"][1] < result["Glazing"][0]
                and result["Blind"][1] < result["Glazing"][0]
            )
        report[tag]["depths_m"][key] = result
    for j in range(27):
        d = V[j + 1] - V[j]
        l = np.linalg.norm(d)
        d /= l
        normal = np.array([-d[1], d[0]])
        loc = xy - V[j]
        s = loc @ d
        t = loc @ normal
        i = (s > 0.1) & (s < l - 0.1) & (t < 0) & (t > -3)
        mid = (V[j] + V[j + 1]) / 2
        ray = sh.LineString([mid, mid - 6 * normal])
        cut = ray.intersection(footprint)
        tab.append(
            [
                tag,
                "F%03d" % j,
                round(sh.distance(sh.Point(mid), cut), 4),
                sum(i),
                sum(i & n),
            ]
        )
save("base-check.csv", "model face mid_inset_m raw_inside3m inside_reserve", tab)
Path("facade-check.json").write_text(json.dumps(report, indent=2))

# The narrow edge bands omit interior class 2 observations. Show both in plan.
import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt

variant = outline({prefix + "GroundReserve": study("Pocket")["Study_GroundReserve"]})
deep = n & ~sh.contains_xy(variant, *xy.T)
dist = sh.distance(P.boundary, sh.points(q[deep, :2]))
report["pocket_test"] = dict(
    released=int(deep.sum()),
    max_depth=float(dist.max()),
    H_min_max=[float(q[deep, 2].min()), float(q[deep, 2].max())],
)
Path("facade-check.json").write_text(json.dumps(report, indent=2))
fig, ax = plt.subplots(figsize=(10, 8), facecolor="#faf9f4")
fig.subplots_adjust(top=0.855, bottom=0.16)
fig.text(
    0.1,
    0.93,
    "Tillett   /   ground below R11",
    fontsize=22,
    weight="bold",
    color="#153445",
)
fig.text(
    0.1,
    0.89,
    "SE circle   •   Facing the F009–011 step   •   18 April 2023   /   north up",
    fontsize=11,
)
ax.set_facecolor("#faf9f4")
x0 = V[10]
ax.fill(*(np.array(footprint.exterior.coords) - x0).T, color="#e1e8e6")
ax.plot(*(V - x0).T, color="#153445", label="GIS roof edge", lw=2)
for poly, col, label in [
    (footprint, "#077e72", "Candidate"),
    (variant, "#bd5826", "Pocket study"),
]:
    ax.plot(
        *(np.array(poly.exterior.coords) - x0).T,
        color=col,
        lw=2,
        ls="--" if poly == variant else "-",
        label=label
    )
ax.scatter(*(en(raw[:, :2]) - x0).T, s=5, c="#6e858d", label="Class 2")
ax.scatter(*(xy[deep] - x0).T, s=18, c="#bd5826", label="Conflict")
for k in (9, 10, 11):
    ax.annotate(
        "v" + str(k),
        V[k] - x0,
        xytext=(7, 5),
        textcoords="offset points",
        fontsize=12,
        weight="bold",
    )
a = en(c[codes == "R11", :2]) - x0
ax.scatter(*a.T, marker="+", s=20, c="#4156a5", alpha=0.65, label="R11 overhead")
ax.set(
    aspect="equal",
    xlim=(-13, 5),
    ylim=(-10, 7),
    xlabel="East from v10 (m)",
    ylabel="North from v10 (m)",
)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.23), ncol=3, frameon=False)
fig.savefig("previews/PocketPlan.png", dpi=150)
