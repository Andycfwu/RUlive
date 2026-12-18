from site4146 import *
from scipy.ndimage import label
import rasterio
from PIL import Image


def ortho():
    scale = 10
    v, u = np.mgrid[9 : -71 : complex(800), -20 : 95 : complex(1150)]
    xy = en(np.stack([u, v], axis=-1)) / (1200 / 3937)
    im = np.zeros((*u.shape, 3), np.uint8)
    info = []
    for row in rows(M / "coverage.csv"):
        file = (
            Path("../../../phase-1a/cache")
            if row["tile"] in ("H8D8", "I8C5")
            else shared
        ) / row["image"]
        with rasterio.open(file) as r:
            assert r.crs.to_epsg() == 6527
            col, line = (~r.transform) * (xy[:, :, 0], xy[:, :, 1])
            i = (col >= 0) & (line >= 0) & (col < r.width) & (line < r.height)
            y, x = line[i].astype(int), col[i].astype(int)
            win = rasterio.windows.Window.from_slices(
                (y.min(), y.max() + 1), (x.min(), x.max() + 1)
            )
            rgb = r.read([1, 2, 3], window=win)
            mask = r.dataset_mask(window=win)
            yy, xx = y - y.min(), x - x.min()
            assert (mask[yy, xx] > 0).all()
            im[i] = rgb[:, yy, xx].T * (255.0 / np.iinfo(rgb.dtype).max)
            info.append(
                dict(
                    tile=row["image"],
                    crs=6527,
                    bounds=list(r.bounds),
                    nodata=r.nodata,
                    n=int(i.sum()),
                    mask_min=int(mask[yy, xx].min()),
                )
            )
    Path("rasters.json").write_text(json.dumps(info, indent=2))
    Image.fromarray(im).save(".work/ortho.png")


def pieces(a, diag=True):
    ij = np.floor((en(a[:, :2]) - [155370, 187380]) * 2).astype(int)
    mat = np.zeros((300, 300), bool)
    mat[tuple(ij.T)] = True
    lab, n = label(mat, np.ones((3, 3)) if diag else None)
    group = lab[tuple(ij.T)]
    return sorted([a[group == j] for j in range(1, n + 1)], key=len, reverse=True)


if __name__ == "__main__":
    ortho()
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(13, 8))
    for j in range(8, 24):
        a = c[codes == "R%02d" % j]
        q = pieces(a)
        print(
            j,
            len(a),
            [len(k) for k in q[:6]],
            np.round(q[0][:, :2].min(0), 2),
            np.round(q[0][:, :2].max(0), 2),
        )
        ax.scatter(*a[:, :2].T, s=13, label=str(j))
        ax.text(*q[0][:, :2].mean(0), str(j))
    ax.plot(*p.T)
    ax.set_aspect("equal")
    ax.set_xticks(np.arange(0, 90, 5))
    ax.set_yticks(np.arange(-65, 1, 5))
    ax.grid(alpha=0.3)
    ax.set_xlim(-4, 80)
    ax.legend(ncols=2)
    plt.tight_layout()
    plt.savefig(".work/groups.png", dpi=95)
