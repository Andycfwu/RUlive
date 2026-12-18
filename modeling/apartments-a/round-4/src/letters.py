"""Original channel lettering from local fonts. No bitmap signs or embedded fonts."""

from mesh import *
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from functools import lru_cache
from shapely.geometry.polygon import orient


class Trace(BasePen):
    def _moveTo(self, p):
        self.pts = [p]

    def _lineTo(self, p):
        self.pts.append(p)

    def _qCurveToOne(self, b, c):
        a = self.pts[-1]
        for t in (0.25, 0.5, 0.75, 1.0):
            self.pts.append(
                tuple(
                    (1 - t) ** 2 * x + 2 * t * (1 - t) * y + t * t * z
                    for x, y, z in zip(a, b, c)
                )
            )

    def _closePath(self):
        if len(self.pts) > 2:
            self.shape = self.shape.symmetric_difference(Polygon(self.pts).buffer(0))


@lru_cache(None)
def font(name):
    return TTFont("/System/Library/Fonts/Supplemental/" + name + ".ttf")


def label(
    w, text, style, center, z, width, height, front, side, depth=0.19, back=0.085
):
    f = font(style)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    offset = 0
    glyphs = []
    from shapely.affinity import translate, scale

    for ch in text:
        glyph = gs[cmap[ord(ch)]]
        pen = Trace(gs)
        pen.shape = Polygon()
        glyph.draw(pen)
        if not pen.shape.is_empty:
            glyphs.append(translate(pen.shape, xoff=offset))
        offset += glyph.width + (
            0.026 * f["head"].unitsPerEm if style != "Brush Script" else 0
        )
    shape = sh.union_all(glyphs)
    l, b, r, t = shape.bounds
    shape = scale(
        translate(shape, xoff=-(l + r) / 2, yoff=-(b + t) / 2),
        width / (r - l),
        height / (t - b),
        origin=(0, 0),
    )
    for p in sh.get_parts(shape.simplify(0.0038)):
        if p.area < 0.00004:
            continue
        p = orient(p)
        pts = []
        ends = []
        for curve in [p.exterior, *p.interiors]:
            coords = list(curve.coords)
            for a, b in zip(coords, coords[1:]):
                if depth > back:
                    v = [
                        w.pt(center + x, z + y, d)
                        for (x, y), d in [(a, back), (b, back), (b, depth), (a, depth)]
                    ]
                    face(side, *v)
                pts.append(a)
            ends.append(len(pts))
        xy = np.array(pts)
        for tri in mapbox_earcut.triangulate_float64(
            xy, np.array(ends, np.uint32)
        ).reshape(-1, 3):
            if Polygon(xy[tri]).area > 1.0e-7:
                face(front, *[w.pt(center + x, z + y, depth) for x, y in xy[tri]])


# x offset, width, height, text, font, face, side
signs = {
    "80": [
        (-1.23, 2.16, 0.38, "HENRY’S", "Times New Roman Bold", "Ivory", "Crimson"),
        (0.99, 2.23, 0.62, "Diner", "Brush Script", "Ivory", "Crimson"),
    ],
    "50": [
        (-1.96, 2.03, 0.56, "HOJA", "Times New Roman Bold", "Scarlet", "RedEdge"),
        (0.61, 3.02, 0.39, "Asian Fusion", "Arial Bold", "Scarlet", "RedEdge"),
    ],
    "40": [
        (-1.51, 2.32, 0.52, "Kilmer’s", "Trebuchet MS Bold", "Ivory", "Joint"),
        (1.19, 2.72, 0.53, "Market", "Trebuchet MS", "Ivory", "Joint"),
    ],
    "30": [(-.26, 2.96, 0.62, "kite+key", "Arial Bold", "Ivory", "Joint")],
    "20": [
        (-1.448, 0.55, 0.31, "THE", "Arial Narrow Bold", "Ivory", "Joint"),
        (-0.18, 1.857, 0.59, "WRIGHT", "Arial Narrow Bold", "Scarlet", "Ivory"),
        (1.23, 0.79, 0.38, "CUT", "Arial Narrow Bold", "Ivory", "Joint"),
    ],
    "10": [
        (-1.37, 3.27, 0.61, "QDOBA", "Arial Black", "Copper", "Bronze"),
        (1.58, 2.41, 0.145, "MEXICAN EATS", "Arial Bold", "Iron", "Ivory"),
    ],
}


def nameplate(w, key, x, z):
    if key=="40b":
        label(w,"40","Arial",x,z+2.635,.22,.134,"Ivory","Joint",-.237,-.237)
        return
    items = signs[key]
    span = sum(i[1] for i in items) * 0.5
    lo=min(dx-width/2 for dx,width,*_ in items)
    hi=max(dx+width/2 for dx,width,*_ in items)
    for dz in (3.016, 3.382):
        w.bar("Iron", x + lo, x + hi, z + dz, z + dz + 0.057, 0.085, 0.01)
    for offset in np.linspace(lo + 0.19, hi - 0.19, 4 if span > 2 else 3):
        a = x + offset
        w.bar("Iron", a - 0.023, a + 0.023, z + 3.03, 38.945, 0.065, 0.015)
    if key=="10":
        from field import qsign
        qsign(w,x,z+3.228)
    for dx, width, h, text, style, col, edge in ([] if key=="10" else items):
        label(w, text, style, x + dx, z + 3.245, width, h, col, edge)
    if key in ["80", "50", "40", "30", "10"]:
        label(
            w, key, "Arial", x, z + 2.635, 0.21, 0.135, "Ivory", "Joint", -0.237, -0.237
        )
