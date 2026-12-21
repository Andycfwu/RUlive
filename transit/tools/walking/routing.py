"""Offline A* and one-to-many Dijkstra over pedestrian graph schema 1."""

import argparse
import heapq
import json
import math
from pathlib import Path
from typing import NamedTuple

from audit import load_graph


class Arc(NamedTuple):
    to: int
    way: int
    mm: int
    ms: int


class Router:
    """One reusable adjacency index for a walking profile. Endpoints are graph IDs."""

    def __init__(self, graph, *, speed=1.35, stairs=0.75, allow_inferred=False):
        if not all(math.isfinite(v) and v > 0 for v in (speed, stairs)):
            raise ValueError("Speeds must be finite positive metres per second")
        self.speed, self.stairs = speed, stairs
        self.nodes = graph["nodes"]
        self.ways = graph["ways"]
        self.inferred = {
            w
            for w, tags in self.ways.items()
            if w < 0 or tags.get("status") == "inferred"
        }
        self.adj = {}
        # Fixed planar projection for the heuristic only. Calibrate against the
        # actual rounded edge costs, including the shortest sub-metre segments.
        self.xy = {
            n: (lon * math.cos(math.radians(40.5)), lat)
            for n, (lon, lat, _) in self.nodes.items()
        }
        scale = math.inf
        for a, b, w, metres, both in graph["edges"]:
            if not allow_inferred and (w in self.inferred or min(a, b) < 0):
                continue
            mm = round(metres * 1000)
            if mm <= 0:
                raise ValueError("Walking segments must have positive length")
            pace = stairs if self.ways[w]["highway"] == "steps" else speed
            ms = math.ceil(mm / pace)
            self.adj.setdefault(a, []).append(Arc(b, w, mm, ms))
            self.adj.setdefault(b, [])
            if both:
                self.adj[b].append(Arc(a, w, mm, ms))
            span = math.dist(self.xy[a], self.xy[b])
            if span:
                scale = min(scale, mm / span)
        # Triangle inequality bounds remaining cost. Leave slack for floats.
        self.scale = scale * (1 - 1e-10) if math.isfinite(scale) else 0

    def astar(self, start, end, *, optimize="distance"):
        return self._search(start, [end], optimize, True)[end]

    def dijkstra(self, start, ends, *, optimize="distance"):
        return self._search(start, ends, optimize, False)

    def _search(self, start, ends, optimize, use_astar):
        if optimize not in ("distance", "time"):
            raise ValueError("Optimize distance or time")
        result = dict.fromkeys(ends)
        pending = set(result)
        if not pending:
            raise ValueError("Specify at least one destination")
        for n in pending | {start}:
            if n not in self.adj:
                raise ValueError(f"Unknown or excluded walking node {n}")
        fastest = optimize == "time"
        scale = self.scale / max(self.speed, self.stairs) if fastest else self.scale
        goal = self.xy[next(iter(pending))] if use_astar else None
        best = {start: (0, 0)}
        parent = {}
        queue = [(0, 0, 0, start)]
        while queue and pending:
            _, primary, secondary, n = heapq.heappop(queue)
            if best[n] != (primary, secondary):
                continue
            if n in pending:
                result[n] = self._path(start, n, parent)
                pending.remove(n)
                if not pending:
                    break
            for edge in self.adj[n]:
                a, b = (edge.ms, edge.mm) if fastest else (edge.mm, edge.ms)
                cost = primary + a, secondary + b
                if edge.to in best and best[edge.to] <= cost:
                    continue
                parent[edge.to] = n, edge
                best[edge.to] = cost
                lower = int(math.dist(self.xy[edge.to], goal) * scale) if goal else 0
                heapq.heappush(queue, (cost[0] + lower, *cost, edge.to))
        return result

    def _path(self, start, end, parent):
        edges = []
        n = end
        while n != start:
            n, edge = parent[n]
            edges.append(edge)
        edges.reverse()
        ids = [start] + [e.to for e in edges]
        return {
            "nodes": ids,
            "ways": [e.way for e in edges],
            "coordinates": [self.nodes[i][:2] for i in ids],
            "metres": sum(e.mm for e in edges) / 1000,
            "seconds": sum(e.ms for e in edges) / 1000,
            "usesInferred": any(e.way in self.inferred for e in edges) or min(ids) < 0,
            "usesSteps": any(self.ways[e.way]["highway"] == "steps" for e in edges),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path)
    parser.add_argument("start", type=int)
    parser.add_argument("ends", type=int, nargs="+")
    parser.add_argument("--algorithm", choices=["astar", "dijkstra"], default="astar")
    parser.add_argument("--optimize", choices=["distance", "time"], default="distance")
    parser.add_argument("--speed", type=float, default=1.35, help="walking m/s")
    parser.add_argument("--stairs", type=float, default=0.75, help="stair m/s")
    parser.add_argument(
        "--allow-inferred", action="store_true", help="For offline approach review only"
    )
    args = parser.parse_args()
    if args.algorithm == "astar" and len(args.ends) != 1:
        parser.error("Specify one A* target or use --algorithm dijkstra")
    try:
        graph = load_graph(args.graph)
        router = Router(
            graph,
            speed=args.speed,
            stairs=args.stairs,
            allow_inferred=args.allow_inferred,
        )
        if args.algorithm == "astar":
            end = args.ends[0]
            routes = {end: router.astar(args.start, end, optimize=args.optimize)}
        else:
            routes = router.dijkstra(args.start, args.ends, optimize=args.optimize)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {
                "source": graph["source"],
                "algorithm": args.algorithm,
                "optimize": args.optimize,
                "walkMps": args.speed,
                "stairsMps": args.stairs,
                "allowInferred": args.allow_inferred,
                "routes": routes,
            },
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
