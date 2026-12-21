# /// script
# requires-python = ">=3.11"
# dependencies = ["osmium==4.4.0"]
# ///
"""Build the private browser index from the baseline graph and OSM buildings."""

import argparse
import hashlib
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

from approaches import REVIEWED_PBF as SHA256
from audit import load_graph
from graph import components, distance, inside, write_json

CODES = {"25": 0, "20": 1, "10": 2, "30": 3, "60": 4}
# Named campus landmarks without a campus_code in this snapshot.
LANDMARKS = {
    "Rutgers Business School": 0,
    "James Dickson Carr Library": 0,
    "Livingston Apartments B": 0,
    "Livingston Apartments C": 0,
    "Richard Weeks Hall of Engineering": 1,
    "Chemistry and Chemical Biology": 1,
    "Gary and Barbara Rodkin Academic Success Center": 1,
    "Archibald S. Alexander Library": 2,
    "Rutgers Academic Building - East Wing": 2,
    "Rutgers Academic Building - West Wing": 2,
    "Alexander Johnston Hall": 2,
    "Mabel Smith Douglass Library": 3,
    "Mortensen Hall Performing Arts Wing": 3,
    "Institute for Food Nutrition and Health": 4,
}


def footprints(source):
    import osmium

    with source.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("Unexpected OSM snapshot")
    ways = []
    buildings = (
        osmium.FileProcessor(source, osmium.osm.WAY)
        .with_filter(osmium.filter.KeyFilter("building"))
        .with_filter(osmium.filter.KeyFilter("name"))
    )
    for w in buildings:
        name = w.tags["name"]
        campus = CODES.get(w.tags.get("rutgers:campus_code"), LANDMARKS.get(name))
        if (
            campus is None
            or w.tags.get("building") in ("no", "roof", "construction")
            or not w.is_closed()
        ):
            continue
        ways.append(
            (
                w.id,
                name,
                campus,
                w.tags.get("rutgers:building_no", ""),
                [n.ref for n in w.nodes],
            )
        )
    ids = {n for *_, refs in ways for n in refs}
    nodes = {}
    for n in osmium.FileProcessor(source, osmium.osm.NODE).with_filter(
        osmium.filter.IdFilter(ids)
    ):
        if inside(n.location.lon, n.location.lat):
            nodes[n.id] = [n.location.lon, n.location.lat, n.tags.get("entrance")]
    return ways, nodes


def cell(p):
    return math.floor(p[0] * 1000), math.floor(p[1] * 1000)


def grid_index(nodes):
    grid = defaultdict(list)
    for n, point in nodes.items():
        grid[cell(point)].append(n)
    return grid


def projection(p, a, b):
    x = (b[0] - a[0]) * 84500
    y = (b[1] - a[1]) * 111100
    t = (
        0
        if not (x or y)
        else ((p[0] - a[0]) * 84500 * x + (p[1] - a[1]) * 111100 * y) / (x * x + y * y)
    )
    t = min(1, max(0, t))
    point = [round(a[j] + t * (b[j] - a[j]), 7) for j in (0, 1)]
    return t, point


def matched(graph, area, boarding):
    nodes = graph["nodes"]
    for row in boarding["stops"]:
        if row["status"] != "map-match" or len(row["candidates"]) != 1:
            continue
        c = row["candidates"][0]
        a, b, w = c["nearestSegment"]
        if w not in graph["ways"] or a not in nodes or b not in nodes:
            continue
        pid = c["platform"]
        p = area["nodes"][str(pid)][:2]
        t, q = projection(p, nodes[a], nodes[b])
        gap = distance(q, p)
        if gap > 12:
            continue
        yield row, a, b, w, pid, p, t, q, gap


def served_nodes(graph, area, boarding):
    """Components provide candidate endpoints only. Routing still checks direction."""
    labels, _ = components(graph)
    roots = {
        labels[pid if pid == row.get("sharedNode") and pid in labels else a]
        for row, a, _, _, pid, *_ in matched(graph, area, boarding)
    }
    return {n for n, r in labels.items() if r in roots}


def internal(point, outline):
    x, y = point[:2]
    cross = 0
    for a, b in itertools.pairwise(outline):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (
            b[1] - a[1]
        ):
            cross += 1
    return bool(cross % 2)


def nearest_path(outline, grid, nodes, allowed=None):
    nearby = set()
    xs, ys = zip(*(cell(p) for p in outline), strict=True)
    for x in range(min(xs) - 1, max(xs) + 2):
        for y in range(min(ys) - 1, max(ys) + 2):
            nearby.update(grid.get((x, y), ()))
    if allowed is not None:
        nearby.intersection_update(allowed)
    best = None
    for n in nearby:
        if internal(nodes[n], outline) and nodes[n][:2] not in outline:
            continue
        for a, b in itertools.pairwise(outline):
            _, q = projection(nodes[n], a, b)
            option = distance(nodes[n], q), n, q
            if best is None or option < best:
                best = option
    if best is None or best[0] > 35:
        return None
    gap, n, point = best
    return {"node": n, "point": point, "gap": math.ceil(gap)}


def places(graph, buildings, lookup, served=None):
    nodes = graph["nodes"]
    grid = grid_index(nodes)
    # A secondary point can only be on an actual path, never mid-crossing.
    usable = {
        n
        for a, b, w, *_ in graph["edges"]
        for n in (a, b)
        if graph["ways"][w].get("footway") != "crossing"
        and graph["ways"][w]["highway"] != "steps"
    }
    options = usable & served if served else set()
    for wid, name, campus, number, refs in buildings:
        if any(i not in lookup for i in refs):
            continue
        outline = [lookup[i][:2] for i in refs]
        doors = [n for n in refs if n in nodes and lookup[n][2] in ("main", "yes")]
        if doors:
            n = min(doors, key=lambda k: lookup[k][2] != "main")
            primary = {"node": n, "point": nodes[n][:2], "gap": 0}
        else:
            primary = nearest_path(outline, grid, nodes)
            if not primary:
                continue
        result = {
            "id": f"b:{wid}",
            "name": name,
            "number": number,
            "campus": campus,
            **primary,
            "entrance": bool(doors),
        }
        # Keep the closest point (or mapped door) for local walks. Where it
        # has no stop in its component, offer a separate outdoor approach.
        # Never add an edge between the two, even when the gap is zero.
        if served and primary["node"] not in served:
            other = nearest_path(outline, grid, nodes, options)
            if other:
                result["alternate"] = other
        yield result


def pack(graph, area, boarding, buildings):
    if graph["source"].get("reviewOnly") or any(
        w < 0 or t.get("status") == "inferred" for w, t in graph["ways"].items()
    ):
        raise ValueError("Browser requires baseline OSM geometry")
    if any(
        s["sha256"] != SHA256
        for s in (area["source"], graph["source"], boarding["source"])
    ):
        raise ValueError("Inconsistent walking inputs")
    nodes = graph["nodes"]
    ids = sorted(nodes)
    indices = {n: i for i, n in enumerate(ids)}
    points = [nodes[n][:2] for n in ids]
    places_out = []
    for place in buildings:
        entry = dict(place, node=indices[place["node"]])
        if other := place.get("alternate"):
            entry["alternate"] = dict(other, node=indices[other["node"]])
        places_out.append(entry)
    anchors = {}
    splits = defaultdict(list)
    for row, a, b, w, pid, p, t, q, gap in matched(graph, area, boarding):
        # An exact shared ID is stronger than a nearby edge. Otherwise split only
        # the reviewed edge, never bridge the gap between platform and path.
        anchor = {
            "name": row["name"],
            "point": p,
            "gap": math.ceil(gap),
            "shared": pid == row.get("sharedNode") and pid in nodes,
        }
        if anchor["shared"]:
            anchor.update(node=indices[pid], gap=0)
        elif q in [nodes[a][:2], nodes[b][:2]]:
            anchor["node"] = indices[a if q == nodes[a][:2] else b]
        else:
            splits[(a, b, w)].append((t, q, anchor))
        anchors[row["stopId"]] = anchor
    edges = []
    for a, b, w, length, both in graph["edges"]:
        tags = graph["ways"][w]
        flags = (
            int(both)
            + 2 * (tags["highway"] == "steps")
            + 4 * (tags.get("footway") == "crossing")
        )
        previous = indices[a]
        used = 0
        mm = round(length * 1000)
        for t, q, anchor in sorted(
            splits.pop((a, b, w), []), key=lambda split: split[0]
        ):
            at = round(mm * t)
            if at > used and at < mm:
                edges.extend((previous, len(points), at - used, flags))
                previous = len(points)
                points.append(q)
                used = at
            anchor["node"] = previous if at < mm else indices[b]
        edges.extend((previous, indices[b], mm - used, flags))
    if splits:
        raise ValueError("Outdated boarding segment")
    if {p["campus"] for p in places_out} != set(CODES.values()):
        raise ValueError("Missing campus buildings")
    return {
        "schema": 1,
        "source": graph["source"],
        "points": points,
        "edges": edges,
        "stops": anchors,
        "buildings": places_out,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--out", type=Path, default=Path("public/walking-v1.json"))
    args = cli.parse_args()
    directory = args.directory
    graph = load_graph(directory / "graph.json")
    area = json.loads((directory / "area.json").read_text())
    boarding = json.loads((directory / "boarding.json").read_text())
    index = pack(
        graph,
        area,
        boarding,
        places(
            graph,
            *footprints(directory / "nj.osm.pbf"),
            served=served_nodes(graph, area, boarding),
        ),
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.out, index)
    print(
        len(index["points"]),
        "nodes,",
        len(index["edges"]) // 4,
        "edges,",
        len(index["stops"]),
        "approaches,",
        len(index["buildings"]),
        "buildings",
    )
