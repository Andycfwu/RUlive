import tempfile
import unittest
from pathlib import Path

from audit import audit, load_graph, segment_distance
from graph import build, components, exclude, inside, summarize, write_json


def fixture(ways, tags=None):
    nodes = {
        str(i): [-74.45 + i / 10000, 40.5, (tags or {}).get(i, {})] for i in range(1, 9)
    }
    return build(
        {
            "source": {},
            "nodes": nodes,
            "ways": [
                [i, refs, {"highway": "footway", **attrs}]
                for i, (refs, attrs) in enumerate(ways, 1)
            ],
        }
    )


class GraphTests(unittest.TestCase):
    def test_shared_node_and_grade_separation(self):
        g = fixture(
            [([1, 2, 3], {}), ([2, 4], {}), ([5, 6], {"bridge": "yes"})],
            {2: {"highway": "crossing"}},
        )
        stats = summarize(g)
        self.assertEqual(
            (stats["junctions"], stats["crossingNodes"], stats["components"]), (1, 1, 2)
        )
        self.assertEqual(g["ways"][3]["bridge"], "yes")
        self.assertEqual(stats["largestNodes"], 4)

    def test_gaps_and_barriers(self):
        g = fixture([([1, 2, 99, 3, 4, 5, 6, 7, 7], {})], {5: {"barrier": "gate"}})
        labels, _ = components(g)
        self.assertNotEqual(labels[2], labels[3])
        self.assertNotEqual(labels[4], labels[6])
        self.assertEqual(len(g["edges"]), 3)
        self.assertFalse(inside(-74.4, 40.5))

    def test_access(self):
        for tags in [
            {"access": "private"},
            {"foot": "no"},
            {"access": "customers"},
            {"area": "yes"},
            {"foot:conditional": "yes @ (sunrise-sunset)"},
            {"highway": "motorway", "foot": "yes"},
            {"highway": "residential"},
            {"highway": "construction"},
            {"highway": "cycleway"},
            {"indoor": "yes"},
            {"conveying": "forward"},
        ]:
            self.assertTrue(exclude({"highway": "path", **tags}), tags)
        self.assertIsNone(
            exclude({"highway": "cycleway", "access": "no", "foot": "yes"})
        )

    def test_direction_and_lengths(self):
        g = fixture(
            [
                ([1, 2], {"oneway": "yes"}),
                ([2, 3], {"oneway:foot": "-1"}),
                ([4, 5], {"highway": "steps", "oneway:foot": "yes"}),
            ]
        )
        self.assertEqual(
            [(a, b, both) for a, b, _, _, both in g["edges"]],
            [(1, 2, True), (3, 2, False), (4, 5, False)],
        )
        self.assertAlmostEqual(g["edges"][0][3], 8.46, places=1)
        self.assertEqual(summarize(g)["stepsWays"], 1)

    def test_round_trip(self):
        g = fixture([([1, 2, 3], {})])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "graph.json"
            write_json(path, g)
            self.assertEqual(load_graph(path), g)
            g["edges"][0][3] = 0
            write_json(path, g)
            with self.assertRaises(ValueError):
                load_graph(path)

    def test_stop_screen_does_not_connect(self):
        self.assertAlmostEqual(
            segment_distance([0.5, 0.001], [0, 0], [1, 0]), 111.2, places=1
        )
        g = fixture([([1, 2, 3], {}), ([7, 8], {})])
        rows = audit(
            g,
            [
                {"point": g["nodes"][8][:2], "name": "test", "campus": i}
                for i in range(6)
            ],
        )
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0][2], 0)
        self.assertGreater(rows[0][3], 25)
        self.assertEqual(summarize(g)["components"], 2)
