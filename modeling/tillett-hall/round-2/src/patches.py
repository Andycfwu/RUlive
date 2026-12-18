from check import *
from evaluate import pieces

old, prior = load("../round-1/model.glb")


def study(tag):
    return load("studies/" + tag + ".glb")[1]


extra = study("Minor") | study("Strip")
combined = m | extra | study("Canopy")


def highest(t, xy):
    z = np.full(len(xy), -np.inf)
    if not t:
        return z
    a = real(np.concatenate(list(t.values())))
    u = a[:, :2, :2] - a[:, 2:, :2]
    a = a[abs(np.linalg.det(u)) > 1e-9]
    idx, j = sh.STRtree(sh.polygons(a[:, :, :2])).query(
        sh.points(xy), predicate="intersects"
    )
    b = a[j]
    st = np.linalg.solve(
        (b[:, :2, :2] - b[:, 2:, :2]).transpose(0, 2, 1),
        (xy[idx, :2] - b[:, 2, :2])[..., None],
    )[..., 0]
    np.maximum.at(z, idx, b[:, 2, 2] + (st * (b[:, :2, 2] - b[:, 2:, 2])).sum(1))
    return z


def summary(tag, name, err):
    h = err[np.isfinite(err)]
    stats = (
        [*np.percentile(h, [10, 50, 90]), np.percentile(abs(h), 90), max(abs(h))]
        if len(h)
        else []
    )
    return [
        tag,
        name,
        len(err),
        len(err) - len(h),
        int(sum(abs(h) < 0.2)),
        int(sum(abs(h) >= 0.2)),
        *[round(float(x), 4) for x in stats],
        *[""] * (5 - len(stats)),
    ]


def save(path, header, tab):
    with open(path, "w") as f:
        w = csv.writer(f)
        w.writerow(header.split())
        w.writerows(tab)


def hull(t):
    a = real(t)[:, :, :2]
    return sh.union_all(sh.polygons(a)[abs(np.linalg.det(a[:, :2] - a[:, 2:])) > 1e-9])


def key(x):
    ij = np.floor((en(x[:, :2]) - [155370, 187380]) * 2).astype(int)
    return ij[:, 0] * 1000 + ij[:, 1]


def evaluate():
    stations = {}
    for r in rows(M / "coverage.csv"):
        t = tile(r["tile"])
        stations[r["tile"]] = key(t[t[:, 3] == 6])
    a = c[np.char.startswith(codes, "R"), :3]
    labels = codes[np.char.startswith(codes, "R")]
    xy = en(a[:, :2])
    tab = []
    info = []
    ref = [
        r
        for r in rows("../../round-6/review/roof-patches.csv")
        if r["building"] == "4146"
    ]
    assert len(ref) == 23
    for variant, geom in [
        ("prior", prior),
        ("candidate", m),
        ("study_combination", combined),
    ]:
        err = highest(geom, xy) - a[:, 2]
        for r in ref:
            name = r["patch"]
            ix = labels == name
            z = a[ix]
            result = summary(variant, name, err[ix])
            if variant == "prior":
                assert result[2:5] == [
                    int(r[k]) for k in ["cells", "no_hit", "within_200_mm"]
                ], result
                dist = sh.distance(sh.points(z[:, :2]), P.boundary)
                dist[~sh.contains_xy(P, *z[:, :2].T)] *= -1
                comp = pieces(z)
                cross = pieces(z, False)
                hits = [np.isin(key(z), k) for k in stations.values()]
                assert np.any(hits, axis=0).all()
                info.append(
                    [
                        name,
                        len(z),
                        *np.percentile(z[:, 2], [10, 50, 90]).round(4),
                        len(comp),
                        len(comp[0]),
                        len(cross),
                        len(cross[0]),
                        sum(dist < 0),
                        *np.round([min(dist), max(dist)], 3),
                        *[sum(x) for x in hits],
                    ]
                )
            tab.append(result)
            piece = {k: v for k, v in geom.items() if k.endswith("_" + name)}
            tab.append(
                summary(variant + "_piece", name, highest(piece, xy[ix]) - z[:, 2])
            )
    save(
        "patch-support.csv",
        "patch n H10 H50 H90 groups8 largest8 groups4 largest4 outside closest_signed_m furthest_signed_m "
        + " ".join(stations),
        info,
    )
    header = "test patch n no_hit within_200mm hit_outliers delta10 delta50 delta90 p90_abs max_abs"
    save("patch-fit.csv", header, tab)
    ext = np.load(".work/projection.npy")
    inner = a[labels == "R09"]
    strip = []
    for test, geom in [
        ("main", m),
        ("Canopy", study("Canopy")),
        ("Loading", study("Loading")),
        ("Enclosed", study("Enclosed")),
        ("Strip", study("Strip")),
        ("Canopy_and_Strip", combined),
    ]:
        for name, pts in [("R09", inner), ("exterior527", ext)]:
            strip.append(summary(test, name, highest(geom, en(pts[:, :2])) - pts[:, 2]))
    save("strip-fit.csv", header, strip)
    pairs = cKDTree(inner[:, :2]).query_ball_tree(cKDTree(ext[:, :2]), 0.501)
    dif = [inner[i, 2] - ext[j, 2] for i, l in enumerate(pairs) for j in l]
    d = p[20] - p[19]
    d /= np.linalg.norm(d)
    stats = dict(
        touching_pairs=len(dif),
        inner_minus_outer_H=np.percentile(dif, [10, 50, 90]).round(4).tolist(),
        combined_8=[len(x) for x in pieces(np.vstack([ext, inner]))],
    )
    for n, pts in [("R09", inner), ("exterior527", ext)]:
        uv = (pts[:, :2] - p[19]) @ np.column_stack([d, [-d[1], d[0]]])
        stats[n] = dict(
            min=uv.min(0).round(4).tolist(),
            max=uv.max(0).round(4).tolist(),
            H=np.percentile(pts[:, 2], [10, 50, 90]).round(4).tolist(),
        )
    Path("strip.json").write_text(json.dumps(stats, indent=2))
    keep = {}
    prefix = "RUL_TILLETT_"
    for j in range(1, 8):
        k = prefix + "R%02d" % j
        keep[k] = dict(
            symmetric_difference_m2=(hull(prior[k]) ^ hull(m[k])).area,
            top_change_m=float(m[k][:, :, 1].max() - prior[k][:, :, 1].max()),
        )
        assert not any(keep[k].values())
    for label in ["TrialPosts", "CapInfill", "Circular", "Junction"]:
        k = prefix + label
        keep[k] = np.array_equal(prior[k], m[k])
    for k in ["Canopy", "Loading", "Enclosed", "Portico"]:
        aa = load("../round-1/studies/" + k + ".glb")[1]
        bb = study(k)
        keep[k] = aa.keys() == bb.keys() and all(
            np.array_equal(aa[x], bb[x]) for x in aa
        )
    from collections import Counter

    def tri_count(arr):
        return Counter(tuple(t.flatten()) for t in arr)

    pa = load("../round-1/studies/Portico.glb")[1]
    pb = study("Portico")
    keep["F025_prior_triangles_missing"] = sum(
        sum((tri_count(v) - tri_count(pb[k])).values()) for k, v in pa.items()
    )
    k = "RUL_TILLETT_TrialPosts"
    keep["post_footprint_difference_m2"] = (hull(prior[k]) ^ hull(m[k])).area
    keep["post_bounds_equal"] = np.array_equal(
        [prior[k].min((0, 1)), prior[k].max((0, 1))],
        [m[k].min((0, 1)), m[k].max((0, 1))],
    )
    for k in ["R01", "R02"]:
        j = labels == k
        h0 = highest(prior, xy[j])
        h1 = highest(m, xy[j])
        z = a[j, 2]
        keep[k + "_lost_matches"] = int(
            ((abs(h0 - z) < 0.2) & (abs(h1 - z) >= 0.2)).sum()
        )
    keep["primitives"] = [
        sum(len(x["primitives"]) for x in v["meshes"]) for v in [old, data]
    ]
    Path("preservation.json").write_text(json.dumps(keep, indent=2))


if __name__ == "__main__":
    evaluate()
