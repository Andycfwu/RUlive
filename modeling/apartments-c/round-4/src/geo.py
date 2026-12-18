import numpy as np, shapely as sh, sqlite3, csv
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from pathlib import Path

data = Path("../../../phase-1a/results")
a = np.radians(36.4)
c, s = np.cos(a), np.sin(a)
R = np.array([[c, s], [-s, c]])
db = sqlite3.connect("file:" + str(data / "plaza.gpkg") + "?mode=ro", uri=True)
b = db.execute("select geom from Rutgers_footprints where block='C'").fetchone()[0]
assert int.from_bytes(b[4:8], "little") == 6526
gis = sh.from_wkb(b[8 + [0, 32, 48, 48, 64][(b[3] >> 1) & 7] :])
P = orient(Polygon((np.array(gis.exterior.coords) - [155300, 187845]) @ R))
if __name__ == "__main__":
    for i, p in enumerate(P.exterior.coords):
        print(i, np.round(p, 2))
levels = [
    float(d["roof_navd88_m"])
    for d in csv.DictReader(open(data / "roof_sections.csv"))
    if d["building_id"] == "4179"
]
lo = box(80, 9.87, 105, 65)
hi = box(105, 9.92, 195, 62) | box(167.65, -12, 182.35, 11)
parts = [P & lo, P - (hi | lo), P & hi]
cuts = [(box(82, 29.6, 103, 37.2), 40.53), (box(151.5, -14, 160.05, 14), 41.54)]


def xyz(x, y, z):
    return (65 + c * x + s * y, z - 35, 4 + s * x - c * y)


if __name__ == "__main__":
    for i, p in enumerate(parts):
        for g in sh.get_parts(p):
            print(i, np.round(g.exterior.coords, 2))
