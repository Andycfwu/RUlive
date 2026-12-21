import unittest

from export_web import SHA256, pack, places


class Export(unittest.TestCase):
    def setUp(self):
        source = {"sha256": SHA256}
        self.graph = {
            "source": source,
            "nodes": {1: [-74.45, 40.5, {}], 2: [-74.4498, 40.5, {}]},
            "ways": {1: {"highway": "footway"}},
            "edges": [[1, 2, 1, 16.921, False]],
        }
        self.area = {"source": source, "nodes": {"91": [-74.4499, 40.50001, {}]}}
        self.row = {
            "stopId": "123",
            "name": "Hall",
            "status": "map-match",
            "candidates": [{"platform": 91, "nearestSegment": [1, 2, 1]}],
        }
        self.board = {"source": source, "stops": [self.row]}
        self.buildings = [{"campus": i, "node": 1} for i in range(5)]

    def export(self):
        return pack(self.graph, self.area, self.board, self.buildings)

    def test_split_preserves_cost_direction_and_gap(self):
        data = self.export()
        self.assertEqual(sum(data["edges"][2::4]), 16921)
        self.assertEqual(data["edges"][3::4], [0, 0])
        self.assertEqual(data["points"][data["stops"]["123"]["node"]], [-74.4499, 40.5])
        self.assertGreater(data["stops"]["123"]["gap"], 0)

    def test_reject_held_or_inferred(self):
        self.row["status"] = "offset-review"
        self.assertEqual(self.export()["stops"], {})
        self.graph["source"]["reviewOnly"] = True
        with self.assertRaises(ValueError):
            self.export()

    def test_building_door_preferred_and_no_distant_snap(self):
        lookup = {
            1: [-74.45, 40.5, "main"],
            2: [-74.4498, 40.5, None],
            3: [-74.45, 40.5001, None],
            4: [-74.45, 40.52, None],
            5: [-74.45, 40.521, None],
        }
        buildings = [(72, "Hall", 1, "9", [1, 2, 3, 1]), (73, "Far", 2, "7", [4, 5, 4])]
        kept = list(places(self.graph, buildings, lookup))
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["node"], 1)
        self.assertTrue(kept[0]["entrance"])

    def test_secondary_outdoor_approach_never_overwrites_door_or_connects_paths(self):
        self.graph["nodes"].update({3: [-74.4501, 40.5, {}], 4: [-74.4502, 40.5, {}]})
        self.graph["edges"].append([3, 4, 1, 8.5, True])
        lookup = {
            1: [-74.45, 40.5, "main"],
            5: [-74.4499, 40.5, None],
            6: [-74.45, 40.5001, None],
        }
        ways = [(10, "Library", 0, "", [1, 5, 6, 1])]
        result = next(places(self.graph, ways, lookup, {3, 4}))
        self.assertTrue(result["entrance"])
        self.assertEqual(result["node"], 1)
        self.assertEqual(result["alternate"]["node"], 3)
        self.assertEqual(len(self.graph["edges"]), 2)
        self.assertNotIn("alternate", next(places(self.graph, ways, lookup, {1, 2})))
        self.graph["ways"][1]["footway"] = "crossing"
        self.assertNotIn("alternate", next(places(self.graph, ways, lookup, {3, 4})))
