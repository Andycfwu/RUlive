from site4146 import *
from scipy.stats import binned_statistic_2d
from scipy.spatial import Delaunay
from scipy.ndimage import label
import hashlib


def stats(z):
    return np.percentile(z, [10, 50, 90]).round(4).tolist()


def check():
    pts = []
    support = {}
    for r in rows(M / "coverage.csv"):
        name = r["tile"]
        q = tile(name)
        pts.append(q)
        ok = sh.contains_xy(P, *q[:, :2].T)
        counts = [int(np.sum(ok & (q[:, 3] == k))) for k in (6, 2)]
        assert counts == [int(r["inside_class6"]), int(r["inside_class2"])]
        support[name] = counts
    q = np.concatenate(pts)
    X, Y = en(q[:, :2]).T

    def grid(k, step):
        i = q[:, 3] == k
        x = np.arange(155370, 155508, step)
        y = np.arange(187380, 187508, step)
        z = binned_statistic_2d(X[i], Y[i], q[i, 2], "median", bins=(x, y))[0]
        indices = np.where(c[:, 3] == k)[0]
        xi, yi = ((en(c[indices, :2]) - [x[0], y[0]]) / step).astype(int).T
        z1 = z[xi, yi]
        assert np.isfinite(z1).all() and abs(z1 - c[indices, 2]).max() < 0.00051
        return z1

    H = grid(6, 0.5)
    grid(2, 1)
    patches = {}
    for r in levels[1:]:
        code = r["id"]
        z = H[codes[: len(H)] == code]
        s = stats(z)
        assert (
            len(z) == int(r["cells"])
            and abs(np.median(z) - float(r["H_NAVD88"])) < 0.00051
        )
        patches[code] = [len(z), *s]
    seams = []
    for r in rows(M / "seams.csv"):
        x = en(c[: len(H), :2])[:, int(r["axis"] == "N")] - float(r["cut"])
        for test, tag in [
            ((x >= -3) & (x < 0), "negative"),
            ((x >= 0) & (x < 3), "positive"),
        ]:
            a = H[test & (codes[: len(H)] == r["patch"])]
            assert len(a) == int(r[tag + "_n"])
            if len(a):
                assert abs(np.median(a) - float(r[tag + "_H"])) < 0.00051
                seams.append([r["axis"], r["patch"], tag, len(a), *stats(a)])
    sites = P.buffer(7) - P.buffer(1.5)
    pts = c[: len(H), :2]
    ij = ((en(pts) - [155370, 187380]) * 2).astype(int)
    mask = np.zeros((300, 300), bool)
    mask[tuple(ij[sh.contains_xy(sites, *pts.T)].T)] = True
    lab, _ = label(mask, np.ones((3, 3)))
    codes1 = lab[tuple(ij.T)]
    chosen = codes1 == np.argmax(np.bincount(codes1)[1:]) + 1
    xy = pts[chosen]
    offset = sh.distance(P, sh.points(xy)).max()
    assert len(xy) == 527 and abs(offset - 5.592) < 0.001
    print(support, stats(H[chosen]), xy.min(0), xy.max(0))
    master = rows(Path("../../round-6/4146-ground.csv"))
    for d in (1, 3.5):
        records = [r for r in master if float(r["offset_m"]) == d]
        assert len(records) == 124 and all(r["master_H"] == "" for r in records)
    assert len(rows(M / "approaches.csv")) == 124
    data = dict(
        inside6_2=support,
        grid6=len(H),
        grid2=len(g),
        patches_n_p10_median_p90=patches,
        seams=seams,
        projection=dict(
            n=len(xy),
            p10_med_p90=stats(H[chosen]),
            extent=[xy.min(0).tolist(), xy.max(0).tolist()],
            maxOffset=offset,
        ),
        groundHits=[0, 0],
        groundTrials=[124, 124],
        basis=B.tolist(),
        origin=origin.tolist(),
    )
    Path("survey.json").write_text(json.dumps(data, indent=2))
    np.save(".work/projection.npy", c[: len(H)][chosen, :3])
    # Preview TIN uses observed class 2 cells. Limit gaps and avoid crossing the hall.
    f = Delaunay(g[:, :2]).simplices
    a = g[f]
    edge = np.linalg.norm(a[:, :, :2] - np.roll(a[:, :, :2], 1, axis=1), axis=2)
    f = f[edge.max(1) < 3.2]
    np.savez(".work/tin.npz", v=g, f=f)


if __name__ == "__main__":
    check()
