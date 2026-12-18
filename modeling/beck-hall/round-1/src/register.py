from data import *

source = rows(PK / "sources/sources.csv")
for r in source:
    if r["source_id"] == "4145-G01":
        r["url_or_path"] = "../../../phase-1a/sources/LIV.json"


def add(
    key,
    author,
    title,
    url,
    when,
    area,
    feature,
    basis,
    conf,
    limits,
    rights,
    published="",
    digest="",
):
    source.append(
        dict(
            zip(
                source[0].keys(),
                [
                    "4145-" + key,
                    4145,
                    author,
                    title,
                    url,
                    when,
                    published,
                    "2026-12-16",
                    area,
                    feature,
                    basis,
                    conf,
                    limits,
                    rights,
                    author,
                    digest,
                ],
            )
        )
    )


add(
    "V01",
    "Walk Around",
    "Walking - Rutgers University-New Brunswick, Livingston Campus",
    "https://www.youtube.com/watch?v=xCI4uv9-J_U&t=704s",
    "",
    "NW and fork",
    "11:36, 11:45, 11:51, 11:56, 12:01 and 12:06. See VIDEO.md",
    "Observed",
    "medium",
    "High for name. Screened door connection. Capture unknown",
    "Links and notes only",
    "2021-08-15",
)
add(
    "V02",
    "Rutgers Business School - Newark & New Brunswick",
    "Virtual tour of Rutgers Business School at 100 Rock on the Livingston Campus",
    "https://www.youtube.com/watch?v=ukfOjjo9zXE",
    "",
    "Business School lead",
    "00:14, 00:19, 00:35, 04:43",
    "Unknown",
    "low",
    "No positive Beck ID. Dates unresolved",
    "Links and notes only",
)
import os

for key, p, title, feature, when, author in [
    (
        "M01",
        M / "footprint.csv",
        "GIS ring",
        "Controls D1/D2 and 22 edges",
        "",
        "Rutgers GIS Services / RuLive",
    ),
    (
        "M02",
        M / "levels.csv",
        "USGS 3DEP H8D8",
        "Height medians R01–05",
        "2023-04-18",
        "USGS / RuLive",
    ),
    (
        "M03",
        M / "surface_cells.csv",
        "Class 2 and class 6 cells",
        "Preview and roof limits",
        "2023-04-18",
        "USGS / RuLive",
    ),
    (
        "M04",
        M / "approaches.csv",
        "Exterior approach windows",
        "Sill support and grade changes",
        "2023-04-18",
        "USGS / RuLive",
    ),
    (
        "M05",
        M / "projections.csv",
        "Outside returns",
        "F000 and F018 unresolved",
        "2023-04-18",
        "USGS / RuLive",
    ),
    (
        "M06",
        TOP / "phase-1a/cache/H8D8.laz",
        "H8D8 LAZ",
        "Wider preview ground only",
        "2023-04-18",
        "USGS 3DEP",
    ),
    (
        "O01",
        TOP / "phase-1a/cache/H8D8_SE.tif",
        "H8D8 SE orthophoto",
        "North-up overlay only",
        "2025",
        "NJOGIS",
    ),
    (
        "SITE",
        MASTER,
        "Round 5 master",
        "Read-only ground and crown clipping",
        "",
        "RuLive",
    ),
    (
        "CTRL",
        TOP / "modeling/round-6/4145-ground.csv",
        "Master controls",
        "Reproduce intersections at 1 and 3.5 m",
        "",
        "RuLive",
    ),
    (
        "G02",
        TOP / "phase-1a/results/plaza.gpkg",
        "Rutgers footprints",
        "4178 transform check",
        "",
        "Rutgers GIS Services / RuLive",
    ),
    (
        "ARCH",
        PK / "exterior/FACES.md",
        "Exterior review",
        "P01–P13 orientation and limits",
        "",
        "RuLive research",
    ),
    (
        "TEXT",
        ROOT / "src/mesh.py",
        "Procedural textures",
        "Original brick, relief and precast",
        "",
        "RuLive 4145",
    ),
    (
        "FONT",
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        "Arial Bold",
        "Small modeled sign outlines",
        "",
        "Local macOS fonts",
    ),
]:
    add(
        key,
        author,
        title,
        str(p) if key == "FONT" else os.path.relpath(p, ROOT),
        when,
        "4145 / Livingston",
        feature,
        "Estimated" if key in ("TEXT", "FONT", "ARCH") else "Measured",
        "medium" if key in ("M05", "TEXT", "FONT", "ARCH") else "high",
        "Local model controls. No survey accuracy implied.",
        "Local review. No font, source photograph or survey file embedded.",
        digest=sha(p),
    )
with open(ROOT / "sources.csv", "w", newline="") as f:
    w = csv.DictWriter(f, source[0].keys())
    w.writeheader()
    w.writerows(source)
