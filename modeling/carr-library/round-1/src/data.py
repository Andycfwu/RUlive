"""Raw inputs remain read-only. Site coordinates in grid metres."""

import csv, json, math, hashlib, struct
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
TOP = ROOT.parents[2]
PK = TOP / "research/livingston/4147"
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
O = en[5]
U = en[7] - en[6]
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
cells = rows(M / "surface_cells.csv")


def layer(k):
    a = [r for r in cells if r["class"] == str(k)]
    return np.column_stack([uv(xy(a)), [float(r["H_NAVD88"]) for r in a]])


ground = layer(2)
roof = layer(6)
levels = rows(M / "levels.csv")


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


FIT=TOP/'master-round-6-fit/assets/Livingston-fit.glb'
W,L=v[7]
H=45.577
