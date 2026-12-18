from mesh import *
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely import affinity
class Pen(BasePen):
    def _moveTo(self, p):
        self.ps = [p]

    def _lineTo(self, p):
        self.ps.append(p)

    def _qCurveToOne(self, q, r):
        p = self.ps[-1]
        for t in (0.25, 0.5, 0.75, 1):
            self.ps.append(
                [
                    (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c
                    for a, b, c in zip(p, q, r)
                ]
            )

    def _closePath(self):
        if len(self.ps) > 2:
            self.g = self.g.symmetric_difference(Polygon(self.ps).buffer(0))


def label(w, text, x, z, W, H, m, d, b):
    font = TTFont("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    glyphs = font.getGlyphSet()
    off = 0
    parts = []
    for ch in text:
        gl = glyphs[font.getBestCmap()[ord(ch)]]
        pen = Pen(glyphs)
        pen.g = Polygon()
        gl.draw(pen)
        if not pen.g.is_empty:
            parts.append(affinity.translate(pen.g, off))
        off += gl.width + 69
    shape = sh.union_all(parts)
    a, c, A, C = shape.bounds
    shape = affinity.scale(
        affinity.translate(shape, -0.5 * (a + A), -0.5 * (c + C)),
        W / (A - a),
        H / (C - c),
        origin=(0, 0),
    )
    for p in sh.get_parts(sh.orient_polygons(shape.simplify(0.0011))):
        for t in sh.get_parts(sh.constrained_delaunay_triangles(p)):
            face(
                m,
                *[
                    w.pt(x + u, z + v, d)
                    for u, v in list(sh.orient_polygons(t).exterior.coords)[:-1]
                ]
            )
        for line in [p.exterior, *p.interiors]:
            for (u, h), (U, H) in zip(line.coords, line.coords[1:]):
                face(
                    "Cap",
                    w.pt(x + u, z + h, b),
                    w.pt(x + U, z + H, b),
                    w.pt(x + U, z + H, d),
                    w.pt(x + u, z + h, d),
                )


