"""Break B's vertical wall quads into finish zones without touching roof or floor triangles."""

from itertools import pairwise

from surfaces import BASE, BRICK, COPPER, TOP


def assign_walls(meshes, panel):
    for group, slots in meshes.items():
        if not group.startswith("Mass B / "):
            continue
        garden = group.startswith("Mass B / Garden")
        original = "Stone" if garden else "Chalk"
        verts, faces = slots[original]
        keep = slots[original][1] = []
        for face in faces:
            if len(face) != 4:
                keep.append(face)
                continue
            a, b, c, d = [verts[i] for i in face]
            assert a[2] == b[2] and c[2] == d[2]
            # Preserve the original finish inside the two openings, including their returns.
            x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if (-24.1 < x < -13.15 and y < 6.2) or (garden and abs(a[0] - b[0]) > 10 and 29 < y < 38):
                keep.append(face)
                continue

            cuts = [0, 1]
            if max(a[1], b[1]) < -4 and min(a[0], b[0]) < 33.52 < max(a[0], b[0]):
                cuts.insert(1, (33.52 - a[0]) / (b[0] - a[0]))

            def pt(t, z, a=a, b=b):
                return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z)

            for left, right in pairwise(cuts):
                u, v, _ = pt((left + right) / 2, 0)
                corner = u >= 33.52 and (v < -4 or (u > 50 and v < 10))
                # The garden wing continues round the cinema corner below the upper brick.
                lower = BASE if garden or corner else 40.69
                levels = [
                    a[2],
                    *[z for z in (lower, TOP) if a[2] < z < c[2] and (z == lower or corner)],
                    c[2],
                ]
                for low, high in pairwise(levels):
                    mat = original
                    if low >= lower:
                        mat = COPPER if (garden or corner) and high <= TOP else BRICK
                    panel(
                        group, mat, [pt(left, low), pt(right, low), pt(right, high), pt(left, high)]
                    )
