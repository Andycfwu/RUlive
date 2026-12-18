from geo import *
import rasterio as rio
from PIL import Image, ImageDraw

x, y = np.meshgrid(np.arange(78, 195, 0.1), np.arange(60, -12, -0.1))
E, N = 155300 + c * x + s * y, 187845 - s * x + c * y


def sample(name):
    with rio.open(data / (name + ".tif")) as r:
        print(name, r.crs, r.bounds, r.nodata)
        assert (
            r.crs.to_epsg() == 6526
            and r.bounds.left < E.min() < E.max() < r.bounds.right
            and r.bounds.bottom < N.min() < N.max() < r.bounds.top
        )
        i, j = (~r.transform) * (E, N)
        return r.read()[:, j.astype(int), i.astype(int)]


b = sample("roof_sections")[0]
im = Image.fromarray(sample("plaza_ortho")[:3].transpose(1, 2, 0)).convert("RGB")
draw = ImageDraw.Draw(im, "RGBA")


def pts(p):
    return [(round((u - 78) * 10), round((60 - v) * 10)) for u, v in p.exterior.coords]


for i, (p, col) in enumerate(
    zip(parts, [(22, 180, 170), (255, 157, 39), (91, 116, 255)])
):
    print(p.area)
    draw.bitmap((0, 0), Image.fromarray((b == 7 + i).astype("uint8") * 155), col)
    for g in sh.get_parts(p):
        draw.line(pts(g), col, 4)
for v, h in cuts:
    draw.polygon(pts(P & v), (240, 28, 87, 140))
draw.line(pts(P), "white", 1)
draw.rectangle((0, 0, 1170, 39), "#142435")
draw.text(
    (12, 10),
    "4179   /   GIS white   •   USGS samples + roof outlines      7   West 48.515      8   Joyce Kilmer 55.041      9   North + east 61.539      /   Pink passages",
    font_size=16,
)
draw.rectangle((0, 680, 1170, 720), "#142435")
draw.text(
    (12, 690),
    "Street frame   +V up   /   10 px per metre      •      Rutgers GIS   /   USGS 3DEP 2023   /   NJ Office of GIS 2025 orthophoto   •   RuLive overlay",
    font_size=16,
)
im.save("previews/Plan.png")
