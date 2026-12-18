from site4146 import *
import sqlite3, pyproj
from pyproj.transformer import TransformerGroup

root = Path("../../../phase-1a")
pyproj.datadir.append_data_dir(str((root / "cache").resolve()))
ops = TransformerGroup(3424, 6526, always_xy=True)
assert ops.best_available
data = json.loads((root / "sources/LIV.json").read_text())
assert data["spatialReference"]["latestWkid"] == 3424


def polygon(k):
    (f,) = [x for x in data["features"] if x["attributes"]["BldgNum"] == k]
    (r,) = f["geometry"]["rings"]
    return np.array(ops.transformers[0].transform(*np.array(r).T)).T, f["attributes"]


ring, meta = polygon(4146)
res = np.linalg.norm(ring - V, axis=1).max()
assert res < 1e-6 and meta["BldgAddr"] == "53 Avenue E"
db = sqlite3.connect(
    "file:" + str(root / "results/plaza.gpkg") + "?mode=ro&immutable=1", uri=True
)
b = db.execute("SELECT geom FROM Rutgers_footprints WHERE block='B'").fetchone()[0]
ref = sh.from_wkb(b[8 + [0, 32, 48, 48, 64][(b[3] >> 1) & 7] :])
dev = sh.Polygon(polygon(4178)[0]).hausdorff_distance(ref)
assert dev < 1e-6
Path("identity.json").write_text(
    json.dumps(
        dict(
            building=meta,
            vertices=len(ring),
            maxResidual=res,
            check4178=dev,
            area=P.area,
            EN_bounds=sh.Polygon(V).bounds,
        ),
        indent=2,
    )
)
