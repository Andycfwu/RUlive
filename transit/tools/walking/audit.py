"""Read-only proximity screen. No stop connections are added to the graph."""

import json
import math
import sys
from collections import Counter
from pathlib import Path

from graph import EARTH, components, distance, inside

CAMPUSES = ["Livingston", "Busch", "College Ave", "Douglass", "Cook"]


def segment_distance(point, a, b):
    scale = math.cos(math.radians(point[1]))
    x, y = (a[0] - point[0]) * scale, a[1] - point[1]
    dx, dy = (b[0] - a[0]) * scale, b[1] - a[1]
    length2 = dx * dx + dy * dy
    fraction = max(0, min(1, -(x * dx + y * dy) / length2)) if length2 else 0
    return EARTH * math.radians(math.hypot(x + fraction * dx, y + fraction * dy))


def load_graph(path):
    graph = json.loads(path.read_text())
    for key in ("nodes", "ways"):
        graph[key] = {int(k): v for k, v in graph[key].items()}
    if graph["schema"] != 1 or not graph["edges"]:
        raise ValueError("Invalid graph")
    for lon, lat, _ in graph["nodes"].values():
        if not inside(lon, lat):
            raise ValueError("Outside build bounds")
    for a, b, w, length, both in graph["edges"]:
        expected = distance(graph["nodes"][a], graph["nodes"][b])
        if (
            w not in graph["ways"]
            or not isinstance(both, bool)
            or not 0 < length == round(expected, 3)
        ):
            raise ValueError("Invalid edge")
    return graph


def audit(graph, stops):
    labels, _ = components(graph)
    sizes = Counter(labels.values())
    main = sizes.most_common(1)[0][0]
    nodes = graph["nodes"]
    segments = [(nodes[a], nodes[b], labels[a]) for a, b, *_ in graph["edges"]]
    rows = []
    for stop in stops:
        point = stop["point"]
        if stop["campus"] not in range(len(CAMPUSES)):
            continue
        if not inside(*point):
            raise ValueError(f"Study bounds miss {stop['name']}")
        nearest, large, closest = math.inf, math.inf, None
        for a, b, root in segments:
            gap = segment_distance(point, a, b)
            if gap < nearest:
                nearest, closest = gap, root
            if root == main:
                large = min(large, gap)
        rows.append(
            (
                CAMPUSES[stop["campus"]],
                stop["name"],
                nearest,
                large,
                closest,
                sizes[closest],
            )
        )
    if {row[0] for row in rows} != set(CAMPUSES):
        raise ValueError("Expected five campuses in schedule")
    return rows


if __name__ == "__main__":
    graph = load_graph(Path(sys.argv[1]))
    schedule = json.loads(Path(sys.argv[2]).read_text())
    print("Schedule", schedule["sha256"])
    print(
        "Campus | Stop | Nearest segment (m) | Largest component (m) | Nearest root | Nodes"
    )
    rows = audit(graph, schedule["stops"])
    for campus, name, gap, large, component, size in rows:
        print(f"{campus} | {name} | {gap:.1f} | {large:.1f} | {component} | {size}")
    for campus in CAMPUSES:
        subset = [r for r in rows if r[0] == campus]
        print(
            campus,
            len(subset),
            "stops, within 25m of any / largest",
            sum(r[2] <= 25 for r in subset),
            sum(r[3] <= 25 for r in subset),
        )
