import unittest
from copy import deepcopy

from approaches import REVIEWED_PBF, reviewed_graph
from boarding import boardings, match
from graph import build, components


def platform(name, side, lat=40.52):
    return [
        -74.46,
        lat,
        {
            "operator": "Rutgers University",
            "bus": "yes",
            "public_transport": "platform",
            "highway": "bus_stop",
            "name": name,
            "local_ref": side,
        },
    ]


def stop(name):
    return {"id": "test", "campus": 1, "name": name, "point": [-74.46, 40.52]}


class Matching(unittest.TestCase):
    def setUp(self):
        self.area = {
            "nodes": {
                "1": platform("Hill Center", "SB"),
                "2": platform("Hill Center", "NB", 40.5201),
            },
            "platformRoutes": {"1": {"10": "H"}, "2": {"11": "B"}},
            "source": {},
            "ways": [[3, [1, 2], {"highway": "footway"}]],
        }

    def test_direction_beats_distance(self):
        nb = match(stop("Hill Center (NB)"), {"B"}, self.area)
        self.assertEqual(nb["status"], "map-match")
        self.assertEqual(nb["candidates"][0]["platform"], 2)
        self.assertFalse(nb["curbVerified"])
        self.assertEqual(
            match(stop("Hill Center (SB)"), {"B"}, self.area)["status"],
            "route-conflict",
        )

    def test_missing_direction_and_other_agency(self):
        tags = self.area["nodes"]["2"][2]
        for key in ("operator", "local_ref", "public_transport"):
            with self.subTest(key=key):
                old = tags.pop(key)
                self.assertEqual(
                    match(stop("Hill Center (NB)"), {"B"}, self.area)["status"],
                    "unmatched",
                )
                tags[key] = old

    def test_holds(self):
        self.area["nodes"] = {
            "1": platform("Weblin Recreation Center", "NB"),
            "2": platform("Weblin Recreation Center", "SB"),
        }
        result = match(stop("Werblin Recreation Center"), {"H", "A"}, self.area)
        self.assertEqual(result["status"], "multiple-platforms")
        self.area["nodes"] = {"1": platform("RBHS", None)}
        self.assertEqual(
            match(stop("RWJMS Research Tower"), {"H"}, self.area)["status"],
            "name-review",
        )
        self.area["nodes"] = {"1": platform("Student Activities Center", "SB", 40.5206)}
        self.assertEqual(
            match(stop("Student Activities Center (SB)"), {"H"}, self.area)["status"],
            "offset-review",
        )

    def test_only_exact_unique_nodes(self):
        graph = build(self.area)
        original = deepcopy(graph)
        schedule = {
            "sha256": "test",
            "stops": [stop("Hill Center (NB)")],
            "network": [{"id": "B", "patterns": [{"ids": [0, 1]}]}],
        }

        def first():
            return boardings(self.area, graph, schedule)["stops"][0]

        self.assertEqual(first()["sharedNode"], 2)
        schedule["stops"].append(stop("Hill Center (NB)"))
        self.assertEqual(first()["status"], "duplicate-platform")
        self.assertNotIn("sharedNode", first())
        schedule["stops"].pop()
        self.area["nodes"]["3"] = self.area["nodes"].pop("2")
        self.area["platformRoutes"]["3"] = self.area["platformRoutes"].pop("2")
        self.assertNotIn("sharedNode", first())
        self.assertEqual(graph, original)


class Approaches(unittest.TestCase):
    def test_snapshot_lock(self):
        with self.assertRaises(ValueError):
            reviewed_graph({"source": {"sha256": "changed"}})

    def test_inferred_links_and_missing_anchor(self):
        # Endpoint fixtures, not a substitute for the full offline audit.
        endpoints = {
            12650381551: [-74.4631235, 40.515594],
            13429577181: [-74.4635512, 40.5150007],
            13429577182: [-74.4635302, 40.5148626],
            2409343105: [-74.4637867, 40.5141901],
            5764441977: [-74.4358842, 40.4828754],
            13670515953: [-74.4359898, 40.4814594],
        }
        raw = {"source": {"sha256": REVIEWED_PBF}, "nodes": {}, "ways": []}
        for i, (n, (x, y)) in enumerate(endpoints.items(), 1):
            raw["nodes"][n] = [x, y, {}]
            raw["nodes"][i] = [x, y + 0.00001, {}]
            raw["ways"].append([i, [i, n], {"highway": "footway"}])
        g = reviewed_graph(raw)
        self.assertTrue(g["source"]["reviewOnly"])
        self.assertEqual(g["ways"][-4]["footway"], "crossing")
        labels, _ = components(g)
        self.assertEqual(labels[-12], labels[13670515953])
        # Without the mapped crossing, no direct Sutphen connection is permitted.
        self.assertNotEqual(labels[12650381551], labels[2409343105])
        raw["ways"].pop()
        with self.assertRaises(ValueError):
            reviewed_graph(raw)
