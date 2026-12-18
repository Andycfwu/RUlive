from mesh import *
import sys

draft = "--block" in sys.argv
materials()
if not draft:
    from walls import *
# Original clockwise ring. All exterior facade axes run in the reverse direction.
for key, (p, h) in regions.items():
    group(key)
    top("Roof", p, h)
    points = list(sh.orient_polygons(p).exterior.coords)
    for a, b in zip(points, points[1:]):
        w = Axis(np.array(a), np.array(b))
        pt = w.pos(w.l * 0.5)
        ds = [sh.LineString([v[i], v[i + 1]]).distance(sh.Point(pt)) for i in range(22)]
        i = int(np.argmin(ds))
        group(key + "Edges")
        if min(ds) > 1e-5:
            adj = [
                k
                for k, (q, z) in regions.items()
                if k != key and q.distance(sh.Point(pt)) < 1e-5
            ]
            # Split abutting seam if it changes neighbor partway along.
            for k, (q, z) in regions.items():
                if h <= z:
                    continue
                seam = sh.LineString([a, b]).intersection(q.boundary)
                for line in sh.get_parts(seam):
                    if line.length < 1e-6:
                        continue
                    u, U = sorted((np.asarray(line.coords) - a) @ w.x)[
                        :: len(line.coords) - 1
                    ]
                    flat(w, "Brick", u, U, z, h)
                    bar(w, "Cap", u, U, h - 0.014, h + 0.14, 0.041, -0.19)
            continue
        if key != "R03":
            bar(w, "Cap", 0, w.l, h - 0.008, h + 0.14, 0.04, -0.173)
        if draft:
            flat(w, "Brick", 0, w.l, 32.27, h)
        else:
            facade(w, i, key, h)
for k, (i, x, X, h, l, r, D) in entries.items():
    group("Landing" + k)
    w = edge(i)
    bar(w, "Stone", l, r, h - 0.60, h, D, -0.28)
if not draft:
    extras()
write("previews/Block.glb" if draft else "model.glb")
