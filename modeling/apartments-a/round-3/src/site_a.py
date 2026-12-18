import sqlite3, csv, math
from pathlib import Path
import shapely as sh, numpy as np, tifffile
from shapely.geometry import Polygon, box
from PIL import Image, ImageDraw

P = Path("../../../phase-1a/results")
db = sqlite3.connect("file:" + str(P / "plaza.gpkg") + "?mode=ro", uri=True)
g, name, address = db.execute(
    "select geom,name,address from Rutgers_footprints where building_id=4177"
).fetchone()
assert int.from_bytes(g[4:8], "little") == 6526
foot = sh.from_wkb(g[8 + [0, 32, 48, 48, 64][(g[3] >> 1) & 7] :])
c, s = math.cos(math.radians(36.4)), math.sin(math.radians(36.4))
R = np.array([[c, -s], [s, c]])
O = np.array([155300, 187845])
A = Polygon((np.array(foot.exterior.coords) - O) @ R.T)
L, H, T = [
    float(d["roof_navd88_m"])
    for d in csv.DictReader(open(P / "roof_sections.csv"))
    if d["block"] == "A"
]


def raster(n):
    f = tifffile.TiffFile(P / (n + ".tif"))
    m = f.geotiff_metadata
    a = f.asarray()
    r = m["ModelPixelScale"][0]
    assert (
        m["ProjectedCSTypeGeoKey"] == 6526
        and m["ModelTiepoint"][3:5] == [155070, 187972]
        and np.allclose(np.array(a.shape[:2]) * r, [272, 440])
    )
    return a, r, f.pages[0].nodata


def sample(n, xy):
    a, r, nodata = raster(n)
    ij = np.floor((xy @ R + O - [155070, 187972]) / [r, -r]).astype(int)
    assert (ij >= 0).all() and (ij < a.shape[:2][::-1]).all()
    v = a[ij[..., 1], ij[..., 0]]
    if v.ndim == ij.ndim - 1:
        v = np.where(v == nodata, np.nan, v)
    return v


if __name__ == "__main__":
    print(name, address, np.array(A.exterior.coords).round(2))
    y, x = np.mgrid[12:-150:-0.16, -145:-70:0.16]
    xy = np.stack([x, y], -1)
    z = sample("building_navd88_m", xy)
    im = sample("plaza_ortho", xy)
    col = np.full_like(im, 35)
    for h, k in [(L, [255, 180, 75]), (H, [50, 180, 240]), (T, [245, 80, 110])]:
        col[abs(z - h) < 0.45] = k
    out = Image.fromarray(np.hstack([im, col]))
    d = ImageDraw.Draw(out)
    for i in (0, im.shape[1]):
        d.line(
            [((x + 145) / 0.16 + i, (12 - y) / 0.16) for x, y in A.exterior.coords],
            fill="white",
        )
        for y in range(-145, 13, 5):
            d.text((i, (12 - y) / 0.16), str(y))
        for x in range(-140, -70, 5):
            d.text((i + (x + 145) / 0.16, 525), str(x))
    out.save(".work/map.png")
