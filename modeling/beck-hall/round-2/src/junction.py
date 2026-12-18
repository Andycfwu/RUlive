"""Find actual intrusions from master props, not just bounding boxes."""

from contact import *


def clip(q, axis, b):
    out = []
    for i, p in enumerate(q):
        a = q[i - 1]
        if (a[axis] <= b) != (p[axis] <= b):
            out.append(a + (p - a) * ((b - a[axis]) / (p[axis] - a[axis])))
        if p[axis] <= b:
            out.append(p)
    return np.array(out)


w = edge(20)
contacts = []
for n, m, t in read(MASTER, lambda k: k.startswith(("Trees", "Furniture"))):
    tri = t[((t.max(1) > [-22, -20.1, 32]) & (t.min(1) < [66, 7, 51])).all(1)]
    for q in tri:
        assert n == "Trees / Crowns" and q[:, 1].min() > 5
        a = clip(q, 2, NW)
        if not len(a):
            continue
        rel = a[:, :2] - w.p
        assert (rel @ w.x).min() > 0 and (rel @ w.x).max() < w.l
        pts = clip(np.c_[rel @ w.x, rel @ w.d, a[:, 2]], 1, 0)
        for x, d, h in pts:
            contacts.append(
                [
                    n,
                    20,
                    round(w.l - x, 4),
                    *grid(w.pos(x, d)).round(5),
                    round(h, 5),
                    round(-d, 5),
                ]
            )
table("crown.csv", "master_node edge from_v20_m E N H depth_inside_wall_m", contacts)
print("Master crown points inside F020 at or below roof", len(contacts))
if contacts:
    print("Worst crown overlap", max(contacts, key=lambda r: r[-1]))
