"""Cross-check GTFS stops against Rutgers OSM platforms without moving feed pins."""

import json
import sys
from collections import Counter
from pathlib import Path

from approaches import reviewed_graph
from audit import CAMPUSES, audit, segment_distance
from graph import components, distance, inside, write_json

ALIASES = {
    "Allison Road Classrooms": "Allison Road Classroom Building",
    "Science Building": "Science Buildings",
    "Werblin Recreation Center": "Weblin Recreation Center",
    "SoCam Apts": "SoCam Apartments",
    "Henderson": "Henderson Apartments",
    "RWJMS Research Tower": "RBHS",  # Candidate only. A campus label is ambiguous.
}
ROUTES = {"WEEKEND 1": "WKND1", "WEEKEND 2": "WKND2", "B/L": "BL", "HELIX": "HLX"}


def candidates(stop, routes, area):
    name = stop["name"]
    side = None
    if name.endswith((" (NB)", " (SB)")):
        side, name = name[-3:-1], name[:-5]
    expected = ALIASES.get(name, name).casefold()
    found = []
    for key, (lon, lat, tags) in area["nodes"].items():
        if (
            tags.get("highway") != "bus_stop"
            or tags.get("public_transport") != "platform"
            or tags.get("operator") != "Rutgers University"
            or tags.get("bus") != "yes"
            or tags.get("name", "").casefold() != expected
        ):
            continue
        if side and tags.get("local_ref") != side:
            continue
        gap = distance(stop["point"], [lon, lat])
        if gap > 80:
            continue
        relations = {
            rid: ref
            for rid, ref in area["platformRoutes"].get(key, {}).items()
            if ROUTES.get(ref.upper(), ref.upper()) in routes
        }
        found.append(
            {
                "platform": int(key),
                "osmName": tags["name"],
                "side": tags.get("local_ref"),
                "offsetM": round(gap, 2),
                "relations": relations,
            }
        )
    return found


def match(stop, routes, area):
    found = candidates(stop, routes, area)
    if not found:
        status = "unmatched"
    elif len(found) > 1:
        status = "multiple-platforms"
    elif not found[0]["relations"]:
        status = "route-conflict"
    elif found[0]["osmName"] == "RBHS":
        status = "name-review"
    elif found[0]["offsetM"] > 50:
        status = "offset-review"
    else:
        status = "map-match"
    return {
        "stopId": stop["id"],
        "name": stop["name"],
        "status": status,
        "candidates": found,
        "curbVerified": False,
    }


def boardings(area, graph, schedule):
    labels, _ = components(graph)
    main = Counter(labels.values()).most_common(1)[0][0]
    nodes = graph["nodes"]
    rows = []
    for index, stop in enumerate(schedule["stops"]):
        if stop["campus"] not in range(len(CAMPUSES)):
            continue
        if not inside(*stop["point"]):
            raise ValueError("Schedule outside reviewed area")
        routes = {
            r["id"]
            for r in schedule["network"]
            if any(index in pattern["ids"] for pattern in r["patterns"])
        }
        row = match(stop, routes, area)
        for candidate in row["candidates"]:
            pid = candidate["platform"]
            point = area["nodes"][str(pid)]
            # Report the closest walking segment for manual review only. No
            # inferred connectors across a road, a barrier or an unknown curb.
            gap, a, b, wid = min(
                (segment_distance(point, nodes[a], nodes[b]), a, b, w)
                for a, b, w, *_ in graph["edges"]
                if graph["ways"][w].get("footway") != "crossing"
            )
            candidate.update(
                nearestSegment=[a, b, wid],
                pathGapM=round(gap, 2),
                onLargest=labels[a] == main,
            )
        rows.append(row)
    counts = Counter(c["platform"] for row in rows for c in row["candidates"])
    for row in rows:
        if row["status"] == "map-match":
            pid = row["candidates"][0]["platform"]
            if counts[pid] > 1:
                row["status"] = "duplicate-platform"
            elif pid in nodes:
                row["sharedNode"] = pid
    return {"schedule": schedule["sha256"], "source": graph["source"], "stops": rows}


def main(folder, snapshot):
    area = json.loads((folder / "area.json").read_text())
    if "platformRoutes" not in area:
        raise ValueError(
            "Re-run extract.py to retain standalone platforms and bus relations"
        )
    schedule = json.loads(snapshot.read_text())
    graph = reviewed_graph(area)
    gaps = audit(graph, schedule["stops"])
    report = boardings(area, graph, schedule)
    write_json(folder / "review.json", graph)
    write_json(folder / "boarding.json", report)
    for row, (_, _, _, gap, _, _) in zip(report["stops"], gaps, strict=True):
        print(
            row["name"],
            row["status"],
            [c["platform"] for c in row["candidates"]],
            "shared" if "sharedNode" in row else "-",
            round(gap, 1),
        )
    print(Counter(r["status"] for r in report["stops"]))
    print(
        "Within 25 m of largest component",
        sum(gap <= 25 for _, _, _, gap, _, _ in gaps),
        "/",
        len(gaps),
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
