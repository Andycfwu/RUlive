import itertools
import math
import unittest

from routing import Router


def fixture():
    return {
        "nodes": {n: [-74.45 + n / 10000, 40.5, {}] for n in range(1, 7)},
        "ways": {
            1: {"highway": "footway"},
            2: {"highway": "steps"},
            3: {"highway": "footway", "status": "inferred"},
        },
        "edges": [
            [1, 3, 2, 10, True],
            [1, 2, 1, 6, True],
            [2, 3, 1, 6, True],
            [3, 4, 1, 5, False],
            [5, 6, 1, 8, True],
            [4, 5, 3, 4, True],
        ],
    }


class Routing(unittest.TestCase):
    def setUp(self):
        self.graph = fixture()
        self.router = Router(self.graph, speed=1.5, stairs=0.5)

    def test_shortest_and_fastest_differ(self):
        short = self.router.astar(1, 3)
        self.assertEqual(
            (short["metres"], short["seconds"], short["ways"]), (10, 20, [2])
        )
        self.assertTrue(short["usesSteps"])
        quick = self.router.astar(1, 3, optimize="time")
        self.assertEqual(
            (quick["metres"], quick["seconds"], quick["nodes"]), (12, 8, [1, 2, 3])
        )
        self.assertFalse(quick["usesSteps"])
        self.assertEqual(
            quick["coordinates"], [self.graph["nodes"][i][:2] for i in [1, 2, 3]]
        )

    def test_multiple_targets_direction_and_disconnected(self):
        paths = self.router.dijkstra(1, [1, 4, 4, 5, 3], optimize="time")
        self.assertEqual(paths[1]["nodes"], [1])
        self.assertEqual(paths[1]["seconds"], 0)
        self.assertEqual(paths[4]["nodes"], [1, 2, 3, 4])
        self.assertEqual(paths[3]["seconds"], 8)
        self.assertIsNone(paths[5])
        self.assertIsNone(self.router.astar(4, 1))

    def test_review_opt_in(self):
        graph = self.graph
        graph["nodes"][-2] = [-74.45, 40.5, {}]
        graph["edges"].append([5, -2, 1, 1, True])
        with self.assertRaises(ValueError):
            Router(graph).astar(5, -2)
        review = Router(graph, allow_inferred=True)
        self.assertTrue(review.astar(1, 6)["usesInferred"])
        self.assertTrue(review.astar(5, -2)["usesInferred"])
        self.assertFalse(review.astar(5, 6)["usesInferred"])

    def test_validation(self):
        for speed in [0, -1, math.nan, math.inf]:
            with self.assertRaises(ValueError):
                Router(self.graph, stairs=speed)
        with self.assertRaises(ValueError):
            self.router.dijkstra(1, [])
        with self.assertRaises(ValueError):
            self.router.astar(1, 9)
        with self.assertRaises(ValueError):
            self.router.astar(1, 2, optimize="unknown")

    def test_parallel_edges_and_tie_break(self):
        self.graph["edges"].append([1, 3, 1, 10, True])
        result = Router(self.graph).astar(1, 3)
        self.assertEqual(result["ways"], [1])
        self.assertEqual(result["seconds"], 7.408)

    def test_against_exhaustive_paths(self):
        # Independent small-graph oracle catches mistakes shared by both searches.
        for mode in ("distance", "time"):
            for start, end in itertools.permutations(self.router.adj, 2):
                costs = []
                stack = [([start], 0, 0)]
                while stack:
                    path, mm, ms = stack.pop()
                    if path[-1] == end:
                        costs.append((mm, ms) if mode == "distance" else (ms, mm))
                        continue
                    for e in self.router.adj[path[-1]]:
                        if e.to not in path:
                            stack.append(([*path, e.to], mm + e.mm, ms + e.ms))
                for result in [
                    self.router.astar(start, end, optimize=mode),
                    self.router.dijkstra(start, [end], optimize=mode)[end],
                ]:
                    if not costs:
                        self.assertIsNone(result)
                    else:
                        pair = (result["metres"] * 1000, result["seconds"] * 1000)
                        self.assertEqual(
                            pair if mode == "distance" else pair[::-1], min(costs)
                        )
