"""Compare raw class 2 returns and independent ground cells below the roof edge."""

from site4146 import *

raw = np.concatenate([tile(r["tile"]) for r in rows(M / "coverage.csv")])
raw = raw[raw[:, 3] == 2]
table = []
for j, l in enumerate(np.linalg.norm(np.diff(V, axis=0), axis=1)):
    a = [r for r in rows(M / "approaches.csv") if int(r["v1"]) == j]
    d = (p[j + 1] - p[j]) / l
    r = [j, round(l, 3)]
    for k in ["near", "far"]:
        vals = [float(s[k + "_H"]) for s in a if s[k + "_H"]]
        r.extend([len(vals), min(vals, default=""), max(vals, default="")])
    for cloud in [g, raw]:
        vec = cloud[:, :2] - p[j]
        along = vec @ d
        off = vec @ [-d[1], d[0]]
        ix = (
            (along > 0.1)
            & (along < l - 0.1)
            & (off < 0)
            & (off > -3)
            & sh.contains_xy(P, *cloud[:, :2].T)
        )
        z = off[ix]
        r.extend([len(z), round(min(z), 3) if len(z) else ""])
        if cloud is raw:
            vals = []
            for t in np.arange(0, l, 2):
                q = off[ix & (along >= t) & (along < t + 2)]
                vals.append(round(-min(q), 2) if len(q) else "-")
            print(j, len(z), *vals)
    table.append(r)
with open("edge-bands.csv", "w") as f:
    w = csv.writer(f)
    w.writerow(
        "edge length near_stations near_minH near_maxH far_stations far_minH far_maxH cells_inside3m most_inward_cell raw_inside3m most_inward_raw".split()
    )
    w.writerows(table)
