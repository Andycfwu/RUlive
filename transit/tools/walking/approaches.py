"""Offline photo interpretation, kept separate from the OSM-only baseline."""

import itertools

from graph import build, distance, inside

# NJOGIS 2025 six-inch natural color orthophotography. Traced at 1 ft/pixel
# in EPSG:6527, transformed to WGS84. Negative IDs are local, never OSM IDs.
# Recheck the topology and aerial evidence before applying to any other snapshot.
REVIEWED_PBF = "a5a8e9d30f38b683b0c4a8e252fd46f9931961b54d9b094fc69407bf86b600e6"
POINTS = {
    # West sidewalk of Scarlet Knight Way, north of Sutphen Road.
    -1: (-74.4631389, 40.5155496),
    -2: (-74.4632037, 40.515459),
    -3: (-74.4632829, 40.5153328),
    -4: (-74.4633621, 40.5151846),
    -5: (-74.4634413, 40.5151022),
    -6: (-74.4635169, 40.5150556),
    # South of the existing zebra crossing to the stadium entrance plaza.
    -7: (-74.463481, 40.5148085),
    -8: (-74.4634775, 40.5147454),
    -9: (-74.4635135, 40.5146548),
    -10: (-74.4635855, 40.5144929),
    -11: (-74.4636828, 40.5142596),
    # Begin beside the shelter, not at the road center or inside the shelter.
    -12: (-74.4375736, 40.4828921),
    -13: (-74.4374369, 40.4830266),
    -14: (-74.4373289, 40.4831391),
    -15: (-74.4372894, 40.4831638),
    -16: (-74.4372426, 40.4831747),
    -17: (-74.4371995, 40.4831637),
    -18: (-74.4371347, 40.483235),
    # North side of Lipman Drive and the path branching into the campus.
    -19: (-74.4369407, 40.4831251),
    -20: (-74.436664, 40.4829685),
    -21: (-74.436549, 40.4829053),
    -22: (-74.4363908, 40.482897),
    -23: (-74.4361463, 40.4829051),
    -24: (-74.4359882, 40.482905),
    # Continue around the east side of the bend to a mapped crosswalk.
    -25: (-74.436222, 40.4827212),
    -26: (-74.4359094, 40.4825398),
    -27: (-74.4356327, 40.4823832),
    -28: (-74.4355681, 40.4823393),
    -29: (-74.435525, 40.4822871),
    -30: (-74.4354999, 40.4822239),
    -31: (-74.4354892, 40.4821553),
    -32: (-74.4354964, 40.4820922),
    -33: (-74.435518, 40.482029),
    -34: (-74.4355648, 40.4819604),
    -35: (-74.4357052, 40.4817931),
    -36: (-74.4358564, 40.4816175),
}
LINKS = {
    -1: ("sidewalk", [12650381551, -1, -2, -3, -4, -5, -6, 13429577181]),
    -2: ("sidewalk", [13429577182, -7, -8, -9, -10, -11, 2409343105]),
    -3: ("sidewalk", [-12, -13, -14, -15, -16, -17]),
    -4: ("crossing", [-17, -18]),
    -5: ("sidewalk", [-18, -19, -20, -21]),
    -6: ("link", [-21, -22, -23, -24, 5764441977]),
    -7: ("sidewalk", [-21, *range(-25, -37, -1), 13670515953]),
}


def reviewed_graph(area):
    if area["source"]["sha256"] != REVIEWED_PBF:
        raise ValueError("New OSM input requires review of approaches")
    base = build(area)
    nodes = dict(base["nodes"])
    for i, point in POINTS.items():
        if i in nodes or not inside(*point):
            raise ValueError(f"Invalid approach point {i}")
        nodes[i] = [*point, {"source": "NJOGIS 2025"}]
    ways = []
    for wid, (kind, refs) in LINKS.items():
        for a, b in itertools.pairwise(refs):
            if (
                a not in nodes
                or b not in nodes
                or not 0 < distance(nodes[a], nodes[b]) < 36
            ):
                raise ValueError(f"Inspect approach {wid} at {a}, {b}")
        ways.append(
            [
                wid,
                refs,
                {
                    "highway": "footway",
                    "footway": kind,
                    "evidence": "NJOGIS 2025",
                    "status": "inferred",
                },
            ]
        )
    overlay = build({"nodes": nodes, "ways": ways, "source": area["source"]})
    base["nodes"].update(overlay["nodes"])
    base["ways"].update(overlay["ways"])
    base["edges"].extend(overlay["edges"])
    base["source"] = {
        **area["source"],
        "reviewOnly": True,
        "imagery": "NJOGIS 2025 H8D11_NW H8D11_SW H9B4_SE I9A1_SW",
        "imageryUrl": "https://www.nj.gov/njgin/edata/imagery/index.shtml",
    }
    return base
