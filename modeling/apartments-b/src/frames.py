"""Independent tangent audit on serialized GLB data and candidate comparison."""

import numpy as np

from portable import Asset, uses_uv
from site_b import BASE


def verify():
    original = Asset(BASE / "candidate-01/model.glb")
    asset = Asset(BASE / "model.glb")
    d = asset.doc
    assert [n["name"] for n in original.doc["nodes"]] == [n["name"] for n in d["nodes"]]
    assert d["materials"] == original.doc["materials"]
    assert len(d["images"]) == len(original.doc["images"])
    for a, b in zip(original.doc["images"], d["images"], strict=True):
        assert (
            a["name"] == b["name"]
            and original.blocks[a["bufferView"]] == asset.blocks[b["bufferView"]]
        )
    report = []
    removed = 0
    for m, prior in zip(d["meshes"], original.doc["meshes"], strict=True):
        for p, old in zip(m["primitives"], prior["primitives"], strict=True):
            a = p["attributes"]
            mat = d["materials"][p["material"]]
            assert p["material"] == old["material"]
            assert uses_uv(mat) == ("TEXCOORD_0" in a)
            assert ("normalTexture" in mat) == ("TANGENT" in a)
            if "TEXCOORD_0" in old["attributes"] and "TEXCOORD_0" not in a:
                removed += 1
            ix = asset.values(p["indices"]).reshape(-1, 3)
            assert np.array_equal(ix, original.values(old["indices"]).reshape(-1, 3))
            for key, j in a.items():
                if key == "TANGENT":
                    continue
                prev = original.values(old["attributes"][key])
                now = asset.values(j)
                if (
                    key == "POSITION"
                    and mat["name"] in ("B_Door", "B_Cap", "RUL_B_Plinth")
                    and m["name"] in ("RUL_B_Cinema_Storefront", "RUL_B_Retail_West")
                ):
                    assert np.array_equal(prev[:, [0, 2]], now[:, [0, 2]])
                    assert np.isin(np.round((now[:, 1] - prev[:, 1]) * 10000), [0, 60, 75, 110]).all()
                else:
                    assert np.allclose(prev, now, atol=1.0e-6, rtol=0), (m["name"], mat["name"], key)
            if "TANGENT" not in a:
                continue
            xyz, n, uv, tan = [
                asset.values(a[k]).astype(float)
                for k in ["POSITION", "NORMAL", "TEXCOORD_0", "TANGENT"]
            ]
            assert np.isfinite(tan).all() and np.all(np.isin(tan[:, 3], [-1.0, 1.0]))
            assert np.allclose(np.linalg.norm(tan[:, :3], axis=1), 1, atol=1e-6)
            assert np.abs((tan[:, :3] * n).sum(1)).max() < 1e-6
            # Verify every indexed corner directly against +U/+V change on its triangle.
            dn = np.cross(n, tan[:, :3]) * tan[:, 3:]
            a1, b1 = (xyz[ix[:, 1:]] - xyz[ix[:, :1]]).transpose(1, 0, 2)
            d1, d2 = (uv[ix[:, 1:]] - uv[ix[:, :1]]).transpose(1, 0, 2)
            det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
            assert abs(det).min() > 1e-9
            assert np.all(tan[ix, 3] == np.sign(det)[:, None])
            errors = []
            for vec, projection in [
                (tan[:, :3], a1 * d2[:, 1:] - b1 * d1[:, 1:]),
                (dn, b1 * d1[:, :1] - a1 * d2[:, :1]),
            ]:
                axis = (
                    projection
                    / np.linalg.norm(projection, axis=1, keepdims=True)
                    * np.sign(det)[:, None]
                )
                cosine = (vec[ix] * axis[:, None, :]).sum(axis=2)
                assert cosine.min() > 0.9999
                errors.append(float(cosine.min()))
            report.append(
                {
                    "node": m["name"],
                    "material": mat["name"],
                    "vertices": len(tan),
                    "positive_w": int(sum(tan[:, 3] > 0)),
                    "negative_w": int(sum(tan[:, 3] < 0)),
                    "min_uv_det_abs": float(min(abs(det))),
                    "min_uv_cosines": errors,
                }
            )
    assert len(report) == 10 and removed == 60
    return {"removed_uv_sets": removed, "identical_images": len(d["images"]), "normal_mapped": report}
