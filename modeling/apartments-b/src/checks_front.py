"""Physical probes against exported triangles in the local street axes."""

import numpy as np

from site_b import grade


def facing(t):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return -n[:, 1] / np.linalg.norm(n, axis=1)


def ray(t, x, h, near, far):
    # Barycentric coordinates in the plane perpendicular to the street approach.
    p, r, s = t.transpose(1, 0, 2)
    a, b = r - p, s - p
    det = a[:, 0] * b[:, 2] - a[:, 2] * b[:, 0]
    valid = abs(det) > 1e-10
    det[~valid] = 1.0
    u = ((x - p[:, 0]) * b[:, 2] - (h - p[:, 2]) * b[:, 0]) / det
    v = ((h - p[:, 2]) * a[:, 0] - (x - p[:, 0]) * a[:, 2]) / det
    depth = p[:, 1] + u * a[:, 1] + v * b[:, 1]
    return valid & (u >= 0) & (v >= 0) & (u + v <= 1) & (depth >= near) & (depth <= far)


def check_front(triangles, d):
    mats = {m["name"]: m for m in d["materials"]}
    for name, alpha in [("B_ResidentialGlass", 0.34), ("B_ShopGlass", 0.19)]:
        m = mats[name]
        assert m["alphaMode"] == "BLEND"
        assert np.isclose(m["pbrMetallicRoughness"]["baseColorFactor"][3], alpha)
    m = mats["RUL_B_WindowGraphics"]
    assert m["alphaMode"] == "MASK" and np.isclose(m["alphaCutoff"], 0.42)
    protected = {"Window_groups": 644, "Projecting_bays": 12, "Bay_returns": 24, "Portal": 32}
    for key, count in protected.items():
        assert len(triangles["RUL_B_Facade_B_" + key, "B_ResidentialGlass"]) == 2 * count
    assert np.isclose(triangles["RUL_B_Facade_B_Corner_shops", "B_ShopGlass"][:, :, 2].min(), 52.920)
    assert np.isclose(
        triangles["RUL_B_Mass_B_Joyce_Kilmer", "RUL_B_EntryStone"][:, :, 2].max(), 40.69
    )
    letters = []
    for key, mat in [("RUTGERS", "SignRed"), ("CINEMA", "SignWhite")]:
        t = triangles["RUL_B_Letters_" + key, "RUL_B_" + mat]
        letters.append(t)
        assert np.all(facing(t) > 0.999)
        assert t[:, :, 1].max() < -4.91
    x = np.concatenate(letters)[:, :, 0]
    assert np.isclose(np.ptp(x), 4.962) and np.isclose(np.mean([x.min(), x.max()]), -8.65)
    for (obj, mat), t in triangles.items():
        if mat == "RUL_B_WindowGraphics" or (
            obj in ("RUL_B_Retail_West", "RUL_B_Cinema_Storefront") and mat == "B_ShopGlass"
        ):
            assert np.all(facing(t) > 0.999)
    bounds = {
        "street_recess": ([-23.4, -5.2, 35.42], [-14.8, 5.4, 41.94]),
        "copper_passage": ([39, 29.64, 36.63], [50, 37.16, 40.42]),
    }
    for low, high in bounds.values():
        for key, t in triangles.items():
            assert not np.any(np.all((t.max(1) > low) & (t.min(1) < high), axis=1)), key
    probes = {}
    for label, u in [("Cinema", -8.65), ("Starbucks", -45.86), ("16 Handles", -32.67)]:
        v = -4.47 - (u + 13.2) * 0.21 / 63.85 if label == "Cinema" else -4.42 - (u + 52) * 0.08 / 27.9
        # Keep the legacy master audit convention, lip = sill reference + 13 mm.
        group = "RUL_B_Cinema_Storefront" if label == "Cinema" else "RUL_B_Retail_West"
        lips = triangles[group, "RUL_B_Plinth"]
        sill = float(lips[abs(lips[:, :, 0] - u).max(axis=1) < 1.012, :, 2].max()) - 0.013
        assert 0 < sill - grade(u, v - 0.27) - 0.039 < 0.012
        tested = 0
        for dx in [-0.56, -0.37, 0.38, 0.57]:
            for h in [1.29, 1.64, 1.87]:
                hits = []
                for (obj, mat), t in triangles.items():
                    if (
                        t[:, :, 0].min() > u + dx
                        or t[:, :, 0].max() < u + dx
                        or t[:, :, 2].min() > sill + h
                    ):
                        continue
                    n = ray(t, u + dx, sill + h, -6.6, -3.4).sum()
                    hits.extend([mat] * n)
                assert hits == ["B_ShopGlass"], (label, dx, h, hits)
                tested += 1
        probes[label] = {"center_u": u, "sill_navd88_m": sill, "clear_glazed_rays": tested}
    t = triangles["RUL_B_Cinema_Storefront", "B_CinemaRed"]
    assert ray(t, 9.15, 37.04, -4.45, -3.65).any()
    return {
        "door_probes": probes,
        "empty_volumes_uvh": bounds,
        "preserved_residential_glass": protected,
        "letter_width_m": float(np.ptp(x)),
        "letter_width_to_pair": float(np.ptp(x) / 1.94),
    }
