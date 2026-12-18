"""Extra background samples for the preview only. Preserve the packet near the building."""

from data import *
import laspy

path = TOP / "phase-1a/cache/H8D8.laz"
scale = 1200 / 3937
cache = ROOT / ".work/horizon.npy"
if not cache.exists():
    values = []
    with laspy.open(path) as f:
        crs = f.header.parse_crs()
        print("Preview LAS", str(crs.name), crs.to_authority())
        assert [c.to_epsg() for c in crs.sub_crs_list] == [6527, 6360]
        for pts in f.chunk_iterator(1500000):
            mask = (np.asarray(pts.classification) == 2) & (
                np.asarray(pts.withheld) == 0
            )
            x = np.asarray(pts.x) * scale
            y = np.asarray(pts.y) * scale
            mask &= (x > 155022) & (x < 155237) & (y > 187460) & (y < 187660)
            if mask.any():
                values.append(np.c_[x[mask], y[mask], np.asarray(pts.z)[mask] * scale])
    arr = np.concatenate(values)
    unique, inds = np.unique(np.floor(arr[:, :2] / 2), axis=0, return_inverse=True)
    hs = np.array(
        [
            np.median(a)
            for a in np.split(
                arr[np.argsort(inds), 2], np.cumsum(np.bincount(inds))[:-1]
            )
        ]
    )
    out = np.column_stack([uv(unique * 2 + 1), hs])
    out = out[~sh.contains_xy(plan.buffer(11), *out[:, :2].T)]
    print("Outer 2 m preview cells", len(out))
    np.save(cache, out)
