"""OSM pedestrian topology. WGS84 longitude/latitude, lengths in metres."""

import itertools
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile

# Continuous study area, including streets between campuses and downtown.
BOUNDS = [-74.485, 40.457, -74.405, 40.539]
WALK = {"footway", "pedestrian", "steps", "path", "corridor"}
SHARED = {
    "cycleway",
    "bridleway",
    "living_street",
    "residential",
    "service",
    "unclassified",
    "tertiary",
    "track",
}
ALLOW = {"yes", "designated", "permissive", "official"}
CONDITIONS = {
    "foot:forward",
    "foot:backward",
    "foot:conditional",
    "access:conditional",
    "oneway:foot:conditional",
    "opening_hours",
}
EARTH = 6371008.8


def inside(lon, lat):
    west, south, east, north = BOUNDS
    return west <= lon <= east and south <= lat <= north


def write_json(path, data):
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        json.dump(data, out, separators=(",", ":"), sort_keys=True, allow_nan=False)
        out.write("\n")
    Path(out.name).replace(path)


def distance(a, b):
    dx = math.radians(b[0] - a[0]) * math.cos(math.radians((b[1] + a[1]) / 2))
    return EARTH * math.hypot(dx, math.radians(b[1] - a[1]))


def restriction(tags):
    if CONDITIONS.intersection(tags):
        return "conditional"
    if tags.get("foot", tags.get("access", "yes")) not in ALLOW:
        return "access"
    if tags.get("indoor", "no") != "no" or tags.get("construction", "no") != "no":
        return "indoor_or_construction"
    if tags.get("ford", "no") != "no" or tags.get("crossing") == "no":
        return "ford_or_no_crossing"
    if (
        tags.get("barrier", "no") not in {"no", "bollard", "entrance", "kerb"}
        and tags.get("foot") not in ALLOW
    ):
        return "unverified_barrier"
    return None


def exclude(tags):
    road = tags["highway"]
    if road not in WALK and not (road in SHARED and tags.get("foot") in ALLOW):
        return "no_explicit_walkway"
    if tags.get("area") == "yes":
        return "area"
    if tags.get("oneway:foot", "no") not in {
        "no",
        "yes",
        "1",
        "-1",
        "0",
        "true",
        "false",
    }:
        return "unknown_direction"
    if tags.get("conveying", "no") != "no":
        return "conveyor"
    return restriction(tags)


def build(raw):
    nodes = {int(i): node for i, node in raw["nodes"].items()}
    kept, ways, edges = {}, {}, []
    excluded, skipped = Counter(), Counter()
    for wid, refs, tags in raw["ways"]:
        reason = exclude(tags)
        if reason:
            excluded[reason] += 1
            continue
        direction = tags.get("oneway:foot", "no")
        for a, b in itertools.pairwise(refs):
            if a not in nodes or b not in nodes:
                skipped["boundary"] += 1
                continue
            reason = restriction(nodes[a][2]) or restriction(nodes[b][2])
            if reason:
                skipped[reason] += 1
                continue
            length = round(distance(nodes[a], nodes[b]), 3)
            if length <= 0:
                skipped["degenerate"] += 1
                continue
            kept[a], kept[b] = nodes[a], nodes[b]
            ways[wid] = tags
            start, end = (b, a) if direction == "-1" else (a, b)
            edges.append([start, end, wid, length, direction in {"no", "0", "false"}])
    if not edges:
        raise ValueError("Empty walking graph")
    return {
        "schema": 1,
        "source": raw["source"],
        "nodes": kept,
        "ways": ways,
        "edges": edges,
        "excludedWays": excluded,
        "skippedSegments": skipped,
    }


def components(graph):
    # Weak connectivity is an upper bound on reachability for directed edges.
    neighbors = defaultdict(set)
    for a, b, _, _, _ in graph["edges"]:
        neighbors[a].add(b)
        neighbors[b].add(a)
    labels = {}
    for root in sorted(neighbors):
        if root in labels:
            continue
        labels[root] = root
        stack = [root]
        while stack:
            for nxt in neighbors[stack.pop()]:
                if nxt not in labels:
                    labels[nxt] = root
                    stack.append(nxt)
    return labels, neighbors


def summarize(graph):
    labels, neighbors = components(graph)
    sizes = Counter(labels.values())
    main, size = sizes.most_common(1)[0]
    nodes = graph["nodes"]
    return {
        "nodes": len(nodes),
        "ways": len(graph["ways"]),
        "segments": len(graph["edges"]),
        "km": round(sum(e[3] for e in graph["edges"]) / 1000, 3),
        "junctions": sum(len(adj) >= 3 for adj in neighbors.values()),
        "crossingNodes": sum(
            t.get("highway") == "crossing" for _, _, t in nodes.values()
        ),
        "stepsWays": sum(t["highway"] == "steps" for t in graph["ways"].values()),
        "oneWaySegments": sum(not e[4] for e in graph["edges"]),
        "components": len(sizes),
        "largestNodes": size,
        "largestRoot": main,
        "excludedWays": graph["excludedWays"],
        "skippedSegments": graph["skippedSegments"],
    }


if __name__ == "__main__":
    data = build(json.loads(Path(sys.argv[1]).read_text()))
    write_json(Path(sys.argv[2]), data)
    print(json.dumps(summarize(data), indent=2))
