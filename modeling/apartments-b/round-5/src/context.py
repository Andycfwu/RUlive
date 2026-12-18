from read_mesh import load
import numpy as np
from pathlib import Path
import json

m = Path("../../../master-round-3")
planes = []
for name, material, t in load(
    Path(".work/master.glb"),
    lambda n: "Datum" not in n and n.startswith(("Terrain /", "Paths /", "Streets /", "Facade B / Passage floor")),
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
from site_b import xyz
def point(u,v,h):
    x,y,z=xyz([u,v,h])
    return [x,z,-y]
for name,a,b,f in [
    ('CourtStack',[-18.97,26,36.8],[-19.3,39.2,41.4],53),
    ('End', [28,60,36.91],[16.6,54.69,41.2],72),
    ('Return',[-5,60.78,36.84],[13,54.66,42.25],58),
    ('Bay',[20,70,36.92],[20,54.69,46.4],66),
    ('Shade',[-21.13,60.75,36.8],[-17.9,54.64,41.5],67)
]:
    shots[name]=dict(eye=point(*a),target=point(*b),fov=f)
Path("previews/cameras.json").write_text(json.dumps(shots,indent=2)+"\n")
