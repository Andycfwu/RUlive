"""Raw inputs remain read-only. Site coordinates in grid metres."""

import csv, json, math, hashlib, struct
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
TOP = ROOT.parents[2]
PK = TOP / "research/livingston/4145"
M = PK / "measurements"
MASTER = TOP / "master-round-5/assets/RuLive-Master.glb"


def rows(p):
    return list(csv.DictReader(p.open()))


def table(p, fields, values):
    with (ROOT / p).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields.split())
        w.writerows(values)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def xy(a):
    return np.array([[r["E"], r["N"]] for r in a], float)


en = xy(rows(M / "footprint.csv"))
O = en[0]
U = en[7] - en[2]
U /= np.linalg.norm(U)
B = np.array([U, [-U[1], U[0]]])


def uv(p):
    return (np.asarray(p) - O) @ B.T


def grid(p):
    return np.asarray(p) @ B + O


def gl(p):
    a = np.array(p)
    e, n = (grid(a[..., :2]) - [155235, 187849]).T
    return np.column_stack([e, a[..., 2] - 35, -n])


def inv(p):
    x, y, z = np.asarray(p).T
    return np.column_stack([uv(np.column_stack([x, -z]) + [155235, 187849]), y + 35])


v = uv(en)
plan = Polygon(v)
obs = rows(M / "approaches.csv")
checks = rows(TOP / "modeling/round-6/4145-ground.csv")
cells = rows(M / "surface_cells.csv")


def layer(k):
    a = [r for r in cells if r["class"] == str(k)]
    return np.column_stack([uv(xy(a)), [float(r["H_NAVD88"]) for r in a]])


ground = layer(2)
roof = layer(6)
levels = rows(M / "levels.csv")
SE, NW, LINK = [float(r["H_NAVD88"]) for r in levels[1:4]]


class Axis:
    def __init__(self, a, b):
        self.p = np.array(a)
        self.l = np.linalg.norm(b - a)
        self.x = (b - a) / self.l
        self.d = np.array([self.x[1], -self.x[0]])

    def pos(self, x, d=0):
        return self.p + self.x * x + self.d * d

    def pt(self, x, h, d=0):
        return np.r_[self.pos(x, d), h]


def edge(i):
    return Axis(v[i + 1], v[i])


# Divide the mapped outline along seams in measured height support.
nw_mask = box(-25, -14.55, 8.35, 12)
link_mask = box(0, -3.75, 8.35, 1)
regions = {
    "R01": (plan - nw_mask, SE),
    "R02": ((plan & nw_mask) - link_mask, NW),
    "R03": (plan & link_mask, LINK),
}
# left and right stations are in exterior view, x=0 at the second vertex of F.
entries = {
    "NE": (0, 2.53, 7.93, 37.895, 1.35, 8.82, 1.23),
    "SE": (9, 0.092, 1.747, 34.125, 0.05, 1.79, 0.98),
}
# Approximate walk edges for a separate study. No path geometry in the building.
proposals = {
    "NE": (
        0,
        -0.1,
        9.37,
        [
            (0, 37.88, 37.882),
            (1.21, 37.879, 37.882),
            (3.5, 37.858, 37.861),
            (6, 37.84, 37.81),
            (8.7, 37.76, 37.76),
        ],
    ),
    "SE": (
        9,
        0.04,
        1.8,
        [
            (0.975, 34.112, 34.112),
            (1.8, 34.09, 34.09),
            (3.5, 33.835, 33.857),
            (5, 33.59, 33.59),
            (5.9, 33.43, 33.43),
        ],
    ),
}
