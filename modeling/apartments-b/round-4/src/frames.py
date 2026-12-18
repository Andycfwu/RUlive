"""Independent tangent audit on serialized GLB data and candidate comparison."""

import numpy as np

from portable import Asset, uses_uv
from site_b import BASE


def verify():
    original = Asset(BASE.parents[2] / "master-round-3/rear/model.glb")
    asset = Asset(BASE / "model.glb")
    d = asset.doc

    def images(a):
        return {im["name"]: a.blocks[im["bufferView"]] for im in a.doc["images"]}

    assert images(asset) == images(original)
    assert {m["name"] for m in d["materials"]} == {m["name"] for m in original.doc["materials"]}
    report = []
    for m in d["meshes"]:
        for p in m["primitives"]:
            a = p["attributes"]
            mat = d["materials"][p["material"]]
            assert uses_uv(mat) == ("TEXCOORD_0" in a)
            assert ("normalTexture" in mat) == ("TANGENT" in a)
            ix = asset.values(p["indices"]).reshape(-1, 3)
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
    assert len(report) == 15
    return {"normal_mapped": report, "identical_images": len(d["images"])}
