"""Create a portable review package with the source data needed to reproduce the model."""

import json
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

project = Path(__file__).resolve().parents[1]
workspace = project.parent
files = [
    project / p
    for p in (
        "RuLive.html",
        "README.md",
        "materials.csv",
        "references.csv",
        "photo-samples.csv",
        "output/pdf/RuLive-Building-B-Materials.pdf",
        "requirements.txt",
        "package.json",
        "package-lock.json",
        ".gitignore",
    )
]
for folder in ("tools", "review", "renders", "assets", "textures"):
    files += [
        p
        for p in (project / folder).iterdir()
        if p.suffix
        in (".py", ".mjs", ".js", ".css", ".html", ".png", ".jpg", ".blend", ".glb", ".json")
    ]
for p in (
    "phase-1a/results/roof_sections.csv",
    "phase-1a/results/footprint_vertices.csv",
    "phase-1a/results/building_navd88_m.tif",
    "phase-1a/results/plaza_ortho.tif",
    "phase-1a/README.md",
    "phase-1b/README.md",
    "phase-1a/results/ground_navd88_m.tif",
    "phase-1a/results/plaza.gpkg",
    "phase-1a/results/buildings.csv",
    "phase-1a/ground/ground.gpkg",
    "phase-1a/ground/roof_vertices.csv",
    "phase-1a/sources/assets.csv",
    "phase-1a/sources/rutgers_terms.json",
    "phase-1b/support_axes_estimate.csv",
    "phase-1b/references.csv",
):
    files.append(workspace / p)
model = (project / "assets/Livingston-Plaza.glb").read_bytes()
assert (
    json.loads((project / "assets/verification.json").read_text())["sha256"]
    == sha256(model).hexdigest()
)
assert b64encode(model) in (project / "RuLive.html").read_bytes()
manifest = {
    p.relative_to(workspace).as_posix(): sha256(p.read_bytes()).hexdigest() for p in sorted(files)
}
dest = project / "RuLive-Phase-3A-Glass.zip"
with ZipFile(dest, "w", compression=ZIP_DEFLATED, compresslevel=6) as bundle:
    for path in manifest:
        bundle.write(workspace / path, path)
    bundle.writestr("SHA256SUMS", "".join(f"{digest}  {key}\n" for key, digest in manifest.items()))
with ZipFile(dest) as bundle:
    for path, digest in manifest.items():
        assert sha256(bundle.read(path)).hexdigest() == digest
print(f"Checked {len(manifest)} archived files in {dest.name} ({dest.stat().st_size:,} bytes)")
