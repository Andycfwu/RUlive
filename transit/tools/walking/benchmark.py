"""Reproducible local walking benchmark. Optional observations never leave disk."""

import argparse
import csv
import json
import math
import platform
import resource
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns

from audit import load_graph
from check_routes import SAMPLES, check
from routing import Router


def distribution(values):
    ordered = sorted(values)
    return {
        "n": len(ordered),
        "median": round(statistics.median(ordered), 3),
        "p95": round(ordered[math.ceil(0.95 * len(ordered)) - 1], 3),
        "max": round(ordered[-1], 3),
    }


def reference_length(coordinates):
    # Local WGS84 tangent-plane scale at each segment midpoint. This checks
    # arithmetic and projection error only; the geometry itself is unchanged.
    import itertools

    total = 0
    e2 = 0.0066943799901413165
    for (x, y), (xx, yy) in itertools.pairwise(coordinates):
        phi = math.radians((y + yy) / 2)
        d = 1 - e2 * math.sin(phi) ** 2
        east = math.radians(xx - x) * 6378137 * math.cos(phi) / math.sqrt(d)
        north = math.radians(yy - y) * 6378137 * (1 - e2) / d**1.5
        total += math.hypot(east, north)
    return total


def field_errors(router, rows):
    errors = {"metres": [], "seconds": []}
    for row in rows:
        route = router.astar(int(row["from"]), int(row["to"]))
        if not route or route["metres"] <= 0:
            raise ValueError("Field observations must span a connected path")
        for unit, values in errors.items():
            measured = float(row[unit])
            if not math.isfinite(measured) or measured <= 0:
                raise ValueError(f"Invalid observed {unit}")
            values.append(route[unit] - measured)
    if not errors["metres"]:
        raise ValueError("No field observations")
    return {
        unit: {
            "bias": round(statistics.mean(values), 3),
            "absolute": distribution(list(map(abs, values))),
        }
        for unit, values in errors.items()
    }


def benchmark(path, repeats, observations=None):
    if repeats < 1:
        raise ValueError("Need at least one pass")
    start = perf_counter_ns()
    graph = load_graph(path)
    loaded = perf_counter_ns()
    router = Router(graph)
    indexed = perf_counter_ns()
    points = [p for pair in SAMPLES.values() for p in pair]
    cases = [pair for a, b in SAMPLES.values() for pair in [(a, b), (b, a)]]
    times = {"astar": [], "dijkstra": [], "dijkstraNineTargets": []}
    deltas = {}
    for name, (a, b) in SAMPLES.items():
        route = router.astar(a, b)
        check(router, a, b, route)
        deltas[name] = round(
            route["metres"] - reference_length(route["coordinates"]), 3
        )
    for i in range(repeats):
        for a, b in cases:
            costs = set()
            # Alternate first query so neither solver always primes the other.
            for key in ("astar", "dijkstra") if i % 2 else ("dijkstra", "astar"):
                start_ns = perf_counter_ns()
                path_result = (
                    router.astar(a, b) if key == "astar" else router.dijkstra(a, [b])[b]
                )
                times[key].append((perf_counter_ns() - start_ns) / 1e6)
                check(router, a, b, path_result)
                costs.add((path_result["metres"], path_result["seconds"]))
            targets = [p for p in points if p != a]
            start_ns = perf_counter_ns()
            result = router.dijkstra(a, targets)
            times["dijkstraNineTargets"].append((perf_counter_ns() - start_ns) / 1e6)
            costs.add((result[b]["metres"], result[b]["seconds"]))
            if len(costs) != 1:
                raise ValueError("Route cost mismatch")
    report = {
        "python": platform.python_version(),
        "platform": sys.platform,
        "source": graph["source"]["sha256"],
        "fileBytes": path.stat().st_size,
        "loadMs": round((loaded - start) / 1e6, 2),
        "indexMs": round((indexed - loaded) / 1e6, 2),
        "processPeakMiB": round(
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            / (1024**2 if sys.platform == "darwin" else 1024),
            2,
        ),
        "queryMs": {key: distribution(v) for key, v in times.items()},
        "sameGeometryDeltaM": deltas,
        "fieldErrors": None,
    }
    if observations:
        with observations.open(newline="") as f:
            report["fieldErrors"] = field_errors(router, csv.DictReader(f))
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("graph", type=Path)
    cli.add_argument("--repeats", type=int, default=10)
    cli.add_argument("--observations", type=Path)
    args = cli.parse_args()
    print(json.dumps(benchmark(args.graph, args.repeats, args.observations), indent=2))
