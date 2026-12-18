"""Draw two normal cuts plus the unrolled station profile. Heights are absolute."""

from contact import *
from PIL import Image, ImageDraw, ImageFont
import rasterio as rio
from rasterio.windows import from_bounds

out = ROOT / "previews"
paper = "#f7f5ed"
ink = "#1e3545"
muted = "#475e69"
red = "#9f4336"
teal = "#097879"
gold = "#b47825"


def start(w, h):
    global im, d
    im = Image.new("RGB", (w, h), paper)
    d = ImageDraw.Draw(im)


def txt(x, y, s, size=22, c=ink, b=False):
    f = ImageFont.truetype(
        "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if b else "") + ".ttf",
        size,
    )
    d.text((x, y), s, c, font=f)


def dot(p, c, r=5):
    x, y = p
    d.ellipse((x - r, y - r, x + r, y + r), c)


def sections():
    start(1680, 1220)
    txt(54, 32, "4145    /    Beck Hall      •      Two approaches", 38, b=True)
    txt(
        55,
        97,
        "Business School to Dining    /    Unrolled perimeter, starting at v20    /    H in NAVD88 metres    /    Vertical scale exaggerated",
    )
    seq = [20, 21] + list(range(12))
    starts = {}
    a = 0
    for i in seq:
        starts[i] = a
        a += edge(i).l

    def q(s, h):
        return 106 + 1480 * s / a, 525 - (h - 32) * 26

    for h in range(32, 47, 2):
        txt(55, q(0, h)[1] - 11, str(h), 18)
        d.line((q(0, h), q(a, h)), "#dbd7ca", 2)
    for i in seq:
        k = starts[i]
        w = edge(i)
        d.line((q(k, 32), q(k, 46)), "#dbd7ca")
        if w.l > 4:
            txt(q(k, 32)[0], 537, "F%03d" % i, 17)
        z = NW if i >= 20 else SE
        if i == 0:
            d.line([q(k, LINK), q(k + 8.35, LINK)], red, 6)
            k += 8.35
        d.line([q(k, z), q(starts[i] + w.l, z)], red, 6)
    for r in checks:
        i = int(r["v1"])
        if i not in starts or r["offset_m"] != "1":
            continue
        k = starts[i] + float(r["along_m"])
        if r["near_H"]:
            dot(q(k, float(r["near_H"])), teal, 6)
        if r["master_H"]:
            dot(q(k, float(r["master_H"])), gold, 3)
    for i, t, z in [
        (20, "R02   44.123", NW),
        (0, "R03   41.130", LINK),
        (4, "R01   45.485", SE),
    ]:
        x, y = q(starts[i] + 0.5, z)
        txt(x, y - 34, t, 20, red, True)
    txt(110, 427, "High fork   37.844–37.862", 20, teal, True)
    txt(1164, 397, "Notch   34.080–34.089", 20, teal, True)
    txt(55, 591, "●  Class 2 near medians", 21, teal, True)
    txt(390, 591, "●  Master at 1 m", 21, gold, True)
    txt(
        690,
        591,
        "Dark red lines show roof fields. Gaps between observations remain unknown.",
        21,
    )
    m = Site(actual())
    t = Site(trial())
    tree = cKDTree(ground[:, :2])
    for j, (key, (i, x, X, h, l, r, D)) in enumerate(entries.items()):
        w = edge(i)
        mid = (x + X) / 2
        left = 65 + j * 804
        txt(
            left,
            673,
            ["NE    /    Business School fork", "SE    /    Dining notch   •   trial only"][j],
            29,
            ink,
            True,
        )
        txt(
            left,
            718,
            ("F%03d    •    seat %.3f    •    landing %.2f m" % (i, h, D)),
            21,
            red,
            True,
        )

        def p(a, z):
            return left + 145 + a * 95, 1038 - (z - h) * 77

        for off in [-1, 0, 1, 2, 3]:
            txt(left, p(0, h + off)[1] - 13, "%.2f" % (h + off), 17)
            d.line((p(-0.75, h + off), p(5.9, h + off)), "#d9d6cb", 2)
        d.rectangle([p(-0.27, h + 2.31), p(-0.16, h)], fill=ink)
        d.rectangle([p(-0.28, h), p(D, h - 0.6)], fill="#bcac91")
        d.line((p(-0.27, h), p(D, h)), red, 5)
        if j == 0:
            d.rectangle([p(-0.26, 41.10), p(1.54, 40.52)], "#958779")
        for s in [0, 1, 2, 3, 4, 5]:
            txt(p(s, h)[0] - 3, 1145, str(s) + " m", 16)
        for a in np.arange(-0.2, 5.81, 0.04):
            for surface, col in [(m, gold), (t, teal)]:
                z, _ = surface.hit(w.pos(mid, a))
                if z is not None:
                    dot(p(a, z), col, 3)
        txt(
            left + 170,
            955,
            "Metal +13 mm above seat" if not j else "No master ground • wall in default",
            19,
            gold,
            True,
        )
    txt(
        65,
        1184,
        "Lower plots show the centerline perpendicular to each jamb line. Teal uses class 2 triangles within survey coverage. Gold uses master triangles.",
        18,
    )
    im.save(out / "Sections.png")


def overlay(footprints):
    start(1560, 910)
    txt(42, 28, "4145    /    Roof and footprint checks", 34, b=True)
    txt(
        44,
        85,
        "North up     •     EPSG:6526 metres     •     White   Rutgers GIS     /     Coral   exported roofs     /     D1 and D2   controls",
    )
    bounds = (155082, 187518, 155180, 187608)
    with rio.open(TOP / "phase-1a/cache/H8D8_SE.tif") as f:
        print("Full ortho",f.bounds, f.res, "nodata", f.nodata)
        assert f.crs.to_epsg() == 6527
        window = from_bounds(*(np.array(bounds) * 3937 / 1200), transform=f.transform)
        assert f.dataset_mask(window=window).min() > 0
        arr = f.read([1, 2, 3], window=window)
        assert np.all(arr.max(0) > 0)
        a = Image.fromarray(
            np.uint8(arr.transpose(1, 2, 0) * (215.0 / np.iinfo(arr.dtype).max))
        ).resize((735, 675))
    for j, x in enumerate([35, 793]):

        def pt(q):
            e, n = grid(q)
            return x + 7.5 * (e - bounds[0]), 148 + 7.5 * (bounds[3] - n)

        if j == 0:
            im.paste(a, (x, 148))
        else:
            d.rectangle((x, 148, x + 735, 823), ink)
            for r in cells:
                if r["class"] != "6":
                    continue
                a, b = pt(uv([float(r["E"]), float(r["N"])]))
                c = {
                    "R01": "#72c0ae",
                    "R02": "#77a1d2",
                    "R03": "#fbd386",
                    "R04": "#f5b3d8",
                    "R05": "#aa97d2",
                }.get(r["patch"], "#586975")
                d.rectangle((a - 1.8, b - 1.8, a + 1.8, b + 1.8), c)
        d.line([pt(q) for q in v], "white", 5)
        for f in footprints:
            d.line([pt(q) for q in f.exterior.coords], "#ec6444", 2)
        for i, label in [(12, "D1"), (20, "D2")]:
            q = pt(v[i])
            dot(q, "white", 6)
            txt(q[0] + 8, q[1] - 16, label, 19, "white", True)
        txt(x + 655, 167, "↑  N", 22, "white", True)
        d.line((x + 26, 785, x + 101, 785), "white", 4)
        txt(x + 28, 752, "10 m", 18, "white")
    txt(36, 841, "NJOGIS 2025    /    local review only", 20)
    txt(793, 841, "USGS 2023    /    green R01    blue R02  gold R03    pink R04    lilac R05", 17)
    im.save(out / "Overlay.png")


if __name__ == "__main__":
    sections()
    overlay([p for p, h in regions.values()])
