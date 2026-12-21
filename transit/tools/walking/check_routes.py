"""Compare both solvers across five campuses on the pinned offline extracts."""

import argparse
import json
from pathlib import Path

from audit import load_graph
from routing import Router

# Walking path sample nodes near these landmarks, never boarding assignments.
SAMPLES = {
    "Livingston (Plaza to Student Center)": (5708511626, 4728705479),
    "Busch (Student Center to Science Building)": (1947961755, 4645797698),
    "College Ave (Student Center to The Yard)": (13369684775, 8896928835),
    "Douglass (College Hall to Gibbons)": (9002327443, 13679885060),
    "Cook (Lipman Hall to Biel Road)": (13670515941, 5598960953),
}
STADIUM, RODKIN = 2924045316, 12512884986


def check(index, start, end, route):
    if not route or route["nodes"][0] != start or route["nodes"][-1] != end:
        raise ValueError(f"Wrong endpoints {start} -> {end}")
    ids = route["nodes"]
    mm = ms = 0
    for a, b, w in zip(ids[:-1], ids[1:], route["ways"], strict=True):
        arc = next(e for e in index.adj[a] if e.to == b and e.way == w)
        mm += arc.mm
        ms += arc.ms
    if (route["metres"], route["seconds"]) != (mm / 1000, ms / 1000):
        raise ValueError("Path cost mismatch")


def compare(graph, review=False):
    index = Router(graph, allow_inferred=review)
    points = [p for pair in SAMPLES.values() for p in pair] + [STADIUM, RODKIN]
    if review:
        points.append(-12)  # Red Oak approach
    results = {}
    for mode in ["distance", "time"]:
        stats = {"reachable": 0, "disconnected": 0, "inferred": 0}
        for start in points:
            goals = [n for n in points if n != start]
            many = index.dijkstra(start, goals, optimize=mode)
            for end in goals:
                one = index.astar(start, end, optimize=mode)
                other = many[end]
                if one is None and other is None:
                    stats["disconnected"] += 1
                    continue
                for route in (one, other):
                    check(index, start, end, route)
                    if route["usesInferred"] and not review:
                        raise ValueError("Unapproved approach")
                if (one["metres"], one["seconds"]) != (
                    other["metres"],
                    other["seconds"],
                ):
                    raise ValueError(f"Solver disagreement {start} -> {end}")
                stats["reachable"] += 1
                stats["inferred"] += int(one["usesInferred"])
        results[mode] = stats
    for name, (a, b) in SAMPLES.items():
        path = index.astar(a, b)
        check(index, a, b, path)
        results[name] = [path["metres"], path["seconds"]]
    if bool(index.astar(STADIUM, RODKIN)) != review:
        raise ValueError("Unexpected Rodkin connectivity")
    if review and any(
        s["disconnected"] for s in (results["distance"], results["time"])
    ):
        raise ValueError("Review endpoints disconnected")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    folder = parser.parse_args().directory
    base = load_graph(folder / "graph.json")
    overlay = load_graph(folder / "review.json")
    baseline = compare(base)
    if compare(overlay) != baseline:
        raise ValueError("Review input changed default routes")
    print(
        json.dumps({"baseline": baseline, "review": compare(overlay, True)}, indent=2)
    )
