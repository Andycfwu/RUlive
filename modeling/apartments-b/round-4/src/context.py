from read_mesh import load
import numpy as np
from pathlib import Path
import json

m = Path("../../../master-round-3")
planes = []
for name, material, t in load(
    m / "assets/RuLive-Master.glb",
    lambda n: n.startswith(("Terrain /", "Paths /", "Streets /", "Facade B / Passage floor")),
):
    take = (t[:, :, :2].max(1) > [-80, -48]).all(1) & (t[:, :, :2].min(1) < [95, 113]).all(1)
    if take.any():
        planes.append(t[take])
Path(".work/terrain.json").write_text(
    json.dumps(np.concatenate(planes).reshape(-1, 3).round(5).tolist(), separators=(",", ":"))
)
shots = {}
for tab in ("views", "cameras"):
    for name, cam in json.loads((m / ("audit/" + tab + ".json")).read_text())["results"].items():
        if name.startswith("B-"):
            shots[name[2:]] = {k: cam[k] for k in ["eye", "target", "fov"]}
Path("previews/cameras.json").write_text(json.dumps(shots, indent=2) + "\n")
