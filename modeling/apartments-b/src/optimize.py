"""Equivalent browser geometry for small apartment details. Never run before saving the editable file."""

from collections import defaultdict

import bmesh
import numpy as np
from PIL import Image

from finishes import material, paint


def windows(o):
    mesh = o.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    groups = defaultdict(list)
    for f in bm.faces:
        groups[mesh.materials[f.material_index].name].append(f)
    discard = []
    for k in ("B_Silver", "B_Cap"):
        # Phase 3A Wall.elem box order is bottom, top, front, end, back, end.
        # Sash ends run into the head and sill, backs sit behind their gaskets.
        faces = groups[k]
        assert len(faces) % 6 == 0
        for i in range(0, len(faces), 6):
            piece = faces[i : i + 6]
            assert piece[0].normal.z < -0.999 and piece[1].normal.z > 0.999
            assert piece[2].normal.dot(piece[4].normal) < -0.9999
            height = piece[1].verts[0].co.z - piece[0].verts[0].co.z
            omit = [4]
            if k == "B_Silver":
                omit.extend([0, 1] if height > 0.25 else [3, 5])
            elif height < 0.04:
                omit.extend([3, 5])
            discard.extend(piece[j] for j in omit)
    # Narrow slat edges stay at the original 44 mm pitch using a repeating
    # swatch. Preserve the 26 mm bottom weight as geometry.
    for f in groups["B_ShadeEdge"]:
        if np.ptp([v.co.z for v in f.verts]) < 0.01:
            discard.append(f)
    uv = bm.loops.layers.uv.new("BlindPitch")
    for key, tint in [("B_Blind", "a3a19a"), ("B_Linen", "ccc7ba")]:
        m = material("Weave_" + key[2:], tint, 0.78)
        tile = Image.new("RGB", (8, 64), "#" + tint)
        for y in range(9):
            for x in range(8):
                tile.putpixel((x, y), (119, 120, 115))
        paint(m, tile)
        mesh.materials.append(m)
        for f in groups[key]:
            bottom = min(v.co.z for v in f.verts)
            for loop in f.loops:
                loop[uv].uv = (0.5, (loop.vert.co.z - bottom - 0.009) / 0.044)
            f.material_index = len(mesh.materials) - 1
    bmesh.ops.delete(bm, geom=discard, context="FACES")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    print("Retained apartment mesh", len(mesh.polygons), "polygons")


def optimize(objects):
    windows(objects["Facade B / Window groups"])
