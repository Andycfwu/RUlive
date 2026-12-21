import unittest

from benchmark import distribution, field_errors, reference_length
from routing import Router
from test_routing import fixture


class Benchmark(unittest.TestCase):
    def test_metrics(self):
        self.assertEqual(distribution(range(1, 21))["p95"], 19)
        self.assertAlmostEqual(reference_length([[0, 0], [1, 0]]), 111319.49, 2)
        self.assertAlmostEqual(reference_length([[0, 0], [0, 0.001]]), 110.574, 3)

    def test_comparison_uses_measured_values(self):
        index = Router(fixture(), speed=1.5, stairs=0.5)
        observation = {"from": "1", "to": "3", "metres": "12", "seconds": "17"}
        error = field_errors(index, [observation])
        self.assertEqual(error["metres"]["bias"], -2)
        self.assertEqual(error["seconds"]["absolute"]["median"], 3)
        for rows in [
            [],
            [dict(observation, to="6")],
            [dict(observation, seconds="nan")],
        ]:
            with self.assertRaises(ValueError):
                field_errors(index, rows)
