from pathlib import Path
import csv, json
import numpy as np
import shapely as sh

packet = Path("../../../../research/livingston/4146")
shared = packet.parent / "_shared"
M = packet / "measurements"


def rows(f):
    with open(f) as s:
        return list(csv.DictReader(s))


V = np.loadtxt(M / "footprint.csv", delimiter=",", skiprows=1, usecols=(2, 3))
origin = V[26]
u = (V[0] - origin) / np.linalg.norm(V[0] - origin)
v = np.array([-u[1], u[0]])
B = np.stack([u, v])


def local(x):
    return (x - origin) @ B.T


def en(x):
    return np.array(x) @ B + origin


p = local(V)
P = sh.Polygon(p)
levels = rows(M / "levels.csv")
cells = rows(M / "surface_cells.csv")
c = np.array([[i["E"], i["N"], i["H_NAVD88"], i["class"]] for i in cells], float)
c[:, :2] = local(c[:, :2])
codes = np.array([i["patch"] for i in cells])
g = c[c[:, 3] == 2, :3]


def tile(name):
    z = np.load(shared / (name + ".npy"), mmap_mode="r")
    a, b, d, e = sh.Polygon(V).buffer(30).bounds
    x, y = z[:, :2].T
    q = z[(x >= a) & (y >= b) & (x <= d) & (y <= e)].copy()
    q[:, :2] = local(q[:, :2])
    return q


if __name__ == "__main__":
    print(B)
    for i, j in enumerate(p):
        print(i, *j.round(2))
    for i in range(1, 13):
        a = c[codes == "R%02d" % i, :2]
        print(i, a.min(0).round(2), a.max(0).round(2))
    q = np.concatenate([tile(k["tile"]) for k in rows(M / "coverage.csv")])
    np.save(".work/pts.npy", q)
    print(np.unique(q[:, 3], return_counts=True))
