"""Measure installed door geometry and approaches against the read-only site."""

from contact import *
from shapely.geometry import LineString

site_mesh = list(load(MASTER, lambda n: n!="Terrain / Datum" and not n.startswith(("RUL_", "Trees review /"))))
candidate = list(load("model.glb", lambda n: True))


def check():
    with open("approaches.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(
            "bay E N threshold_m leaves frame_width_m tested_width_m depth_m tested_top_above_seat_m above_site_min_mm outer_lip_min_mm outer_lip_max_mm surface".split()
        )
        total = 0
        for row in csv.DictReader(open("bays.csv")):
            if not row["door_axis_m"]:
                continue
            en = np.array([float(row[k]) for k in ("door_E", "door_N")])
            v = np.array([float(row[k]) for k in ("outward_u", "outward_v")])
            u = np.array([-v[1], v[0]])
            c = (en - O) @ R.T + 0.34 * v
            h = float(row["threshold_NAVD88"])
            w = 1.07 if row["bay"] == "N08" else 1.86

            def pt(x, d):
                return c + x * u + d * v

            def local(t):
                a = t[:, :, :2] - c
                return np.stack((a @ u, a @ v, t[:, :, 2] - h), 2)

            # Use actual exported two-triangle glass leaves and concrete threshold top.
            leaves = []
            surface = []
            lips = []
            gaps = []
            for n, m, t in candidate:
                if n != "RUL_A_Retail_" + row["bay"][0]:
                    continue
                if m == "RUL_A_DoorPane":
                    a = local(t)
                    leaves.extend(a[(np.abs(a[:, :, 0]) < w / 2).all(1)])
                if m == "RUL_A_Base":
                    a = local(t)
                    for q, p in zip(t, a):
                        if (
                            abs(p[:, 0]).max() > w / 2 + 0.001
                            or abs(p[:, 2]).max() > 0.04
                        ):
                            continue
                        poly = Polygon(q[:, :2])
                        if poly.area < 0.00001:
                            continue
                        surface.append(poly)
                        coeff = np.linalg.solve(np.c_[q[:, :2], np.ones(3)], q[:, 2])
                        for z, x, y, _ in extrema(poly):
                            gaps.append(coeff @ [x, y, 1] - z)
                        outer = q[abs(p[:, 1] - 0.133) < 0.0001]
                        if len(outer) == 2:
                            for z, x, y, _ in extrema(LineString(outer[:, :2])):
                                lips.append(coeff @ [x, y, 1] - z)
            leaves = np.asarray(leaves)
            assert (
                len(leaves) == (2 if w < 1.1 else 4)
                and abs(leaves[:, :, 1] + 0.39).max() < 0.0001
            )
            shape = sh.union_all(surface)
            assert abs(shape.area - w * 0.873) < 0.0001
            diff = min(gaps)
            assert diff > 0.003, (row["bay"], diff)
            edge = lips
            name = grade(*pt(0, 0.134))[1]
            # Bounding boxes in local coordinates are conservative. Include site props.
            for n, m, t in candidate + site_mesh:
                t = t[(t[:, :, 2].min(1) < h + 2.1) & (t[:, :, 2].max(1) > h + 0.03)]
                a = local(t)
                hits = (
                    (a.min(1) < [w / 2 - 0.09, 1.8, 2.1])
                    & (a.max(1) > [-w / 2 + 0.09, -0.13, 0.03])
                ).all(1)
                assert not hits.any(), (row["bay"], n, m, a[hits][0])
            vals = [round(1000 * z, 2) for z in (diff, min(edge), max(edge))]
            print(row["bay"], "clear approach / slab min, lip min-max mm", *vals, name)
            out.writerow(
                [
                    row["bay"],
                    *en,
                    h,
                    len(leaves) // 2,
                    w,
                    round(w - 0.18, 2),
                    1.93,
                    2.1,
                    *vals,
                    name,
                ]
            )
            total += 1
        assert total == 8


check()
