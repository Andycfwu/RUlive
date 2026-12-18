"""Probe local Building B against the current read-only master ground. No old B triangles."""

import json
from pathlib import Path
import numpy as np
import shapely as sh
from read_mesh import load
from hashlib import sha256

master = Path("../../../master-round-3/assets/RuLive-Master.glb")
project = json.loads(Path("geometry.json").read_text())
results = dict(master=sha256(master.read_bytes()).hexdigest(), buildings={})
data = list(
    load(
        master,
        lambda n: n.startswith(("Terrain /", "Paths /", "Streets /", "Facade B / Passage floor")),
    )
)
data.extend(load("model.glb", lambda n: n.startswith("RUL_B_")))
results["candidate"] = sha256(Path("model.glb").read_bytes()).hexdigest()


def index(u_range, v_range, vertical):
    triangles = []
    mats = []
    names = []
    for name, m, t in data:
        if vertical == name.startswith("RUL_B_"):
            continue
        q = t[
            (t[:, :, 0].max(1) > u_range[0])
            & (t[:, :, 0].min(1) < u_range[1])
            & (t[:, :, 1].max(1) > v_range[0])
            & (t[:, :, 1].min(1) < v_range[1])
        ]
        if not len(q):
            continue
        if not vertical:
            q = q[:, :, [0, 2, 1]]
        xy = q[:, :, :2]
        det = (xy[:, 1, 0] - xy[:, 0, 0]) * (xy[:, 2, 1] - xy[:, 0, 1]) - (
            xy[:, 1, 1] - xy[:, 0, 1]
        ) * (xy[:, 2, 0] - xy[:, 0, 0])
        q = q[abs(det) > 1e-8]
        triangles.extend(q)
        mats.extend([m] * len(q))
        names.extend([name] * len(q))
    p = np.array(triangles)
    tree = sh.STRtree(sh.polygons(p[:, :, :2]))
    coeff = np.linalg.solve(
        np.concatenate([p[:, :, :2], np.ones((len(p), 3, 1))], axis=-1), p[:, :, 2, None]
    ).squeeze(2)

    def hit(x, y, sign=1):
        return max(
            (float(sign * (coeff[i] @ [x, y, 1])), mats[i], names[i])
            for i in tree.query(sh.Point(x, y), predicate="intersects")
        )

    return hit


ground = index((-41, 19), (31, 64), True)
for name, e in project["elevations"].items():
    parking = name == "Parking"
    sign = 1 if parking else -1

    def wall(u):
        return (
            54.659341
            + (u - 1.624255) * (0.026298 / 47.119004 if u < 1.624255 else 0.043447 / 23.734382)
            if parking
            else 39.206113 - (u + 19.327549) * 0.001749
        )

    front = index((-46, 26), (53, 57) if parking else (38.1, 40.2), False)
    u = e["origin"]
    z = e["main"]["lip"]
    report = results["buildings"][name] = {"windows": 0, "doors": []}
    for d in [dict(u=u, width=3.48, bottom=z, kind="entry")] + e["service"]:
        x, h = d["u"], d["bottom"]
        w = d["width"]
        gaps = []
        for k in np.linspace(x - w * 0.49, x + w * 0.49, 65):
            level, _, surface = ground(k, wall(k) + sign * 0.136)
            gaps.append(1000 * (h - level))
            assert surface.startswith("Paths / B "), (x, k, surface)
        report["doors"].append([d["kind"], round(x, 3), round(min(gaps), 2), round(max(gaps), 2)])
        assert min(gaps) > 0 and max(gaps) < 17, (x, min(gaps), max(gaps))
        for k in [x - w * 0.15, x + w * 0.15]:
            v, m, n = front(k, h + 1.51, sign)
            assert m == ("B_ShopGlass" if d["kind"] == "entry" else "RUL_B_Louver"), (x, k, m, n)
            assert v - wall(k) * sign < -0.07
    for b in e["windows"]:
        k = b["u"]
        v, m, n = front(k, 39.71, sign)
        assert m == "B_ResidentialGlass", (k, m, n)
        assert abs(v - wall(k) * sign + 0.116) < 0.0001
        report["windows"] += 1
    clearance = []
    for k in np.linspace(u - 0.84, u + 0.84, 19):
        v, m, _ = front(k, e["main"]["head"] + 0.13, sign)
        assert v - wall(k) * sign > 0.85, (v, m)
        for dist in np.linspace(0.14, 6.1 if parking else 3.3, 100):
            level, _, surface = ground(k, wall(k) + sign * dist)
            assert surface.startswith("Paths /"), (k, dist, surface)
            if dist < e["main"]["projection"]:
                clearance.append(e["main"]["head"] - level)
    report["under_canopy_min_m"] = round(min(clearance), 4)
    report["approach_probes"] = 1900
    assert min(clearance) > 2.4
    if not parking:
        bays = json.loads(Path("../round-3/candidate/court.json").read_text())["glazing"]
        for b in bays:
            k = sum(b["interval"]) / 2
            v, m, n = front(k, 39.75, sign)
            assert m == "B_ResidentialGlass", (k, m, n)
        report["epic_bays"] = len(bays)
        assert len(bays) == 11
    print(name, report)
# Verify the former blind end with horizontal sightline samples and a vertical
# walking envelope through the saved route, including the old V 6.1 wall.
q = np.concatenate([t for n, m, t in data if n.startswith("RUL_B_")])
overlap = (q.min(1) < [-16.1, 10, 38.83]) & (q.max(1) > [-22.15, -5.18, 35.39])
conflicts = q[overlap.all(1)]
assert not len(conflicts), conflicts[:3]
link = index((-23, -15), (-6, 40), True)
route = []
for v in np.linspace(-5.15, 38.95, 443):
    for u in np.linspace(-20.15, -18.18, 11):
        h, _, surf = link(u, v)
        assert surf.startswith("Paths /") or surf == "Facade B / Passage floor", (u, v, h, surf)
        route.append((u, v, h))
q = np.array(route).reshape(-1, 11, 3)
results["link"] = dict(
    samples=len(route),
    obstructions=len(conflicts),
    max_step_between_100mm_probes=float(np.abs(np.diff(q[:, :, 2], axis=0)).max()),
    headroom_in_new_section_m=39.01 - float(q[(q[:, 0, 1] > 6.1) & (q[:, 0, 1] < 9.78), :, 2].max()),
)
assert results["link"]["max_step_between_100mm_probes"] < 0.017
print(results["link"])
from checks_front import ray

building = np.concatenate([t for n, m, t in data if n.startswith("RUL_B_")])
full = building[(building[:, :, 1].min(1) < 39) & (building[:, :, 1].max(1) > -6)]
for u in np.linspace(-19.94, -18.66, 13):
    for z in [36.25, 36.66, 36.91]:
        assert not ray(full, u, z, -5.15, 38.95).any()
results["link"]["clear_sightlines"] = 39
for a, b in [(-19.82, 36.66), (-18.78, 36.66)]:
    assert index((-22, -16), (38.9, 40), False)(a, b, -1)[1] == "B_ShopGlass"
cross = index((38, 51), (29, 38), True)
samples = [cross(u, v)[0] for u in np.linspace(39, 50, 111) for v in np.linspace(29.71, 37.05, 35)]
assert max(samples) < 36.63
results["copper"] = {
    "grade_samples": len(samples),
    "max_ground": max(samples),
    "clear_above_ground_m": 40.42 - max(samples),
}
Path("contacts.json").write_text(json.dumps(results, indent=2) + "\n")
