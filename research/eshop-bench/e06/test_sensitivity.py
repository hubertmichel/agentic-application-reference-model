"""Anchor the one-step analytical scores in the unmodified E01 implementation."""
from fractions import Fraction as F
import unittest

from decision import initial, issued
from policies import choose
from sensitivity import grid, scenario


class SensitivityTests(unittest.TestCase):
    def test_nominal_gains_and_prices(self):
        item = scenario("q2", F(1), 3, 2)
        action, gains = choose(initial(issued("Both")), "D1")
        self.assertEqual(item["calibrated_first"], action)
        for q in ("q1", "q2"):
            self.assertAlmostEqual(gains[q], float(item["gain_" + q]))
        self.assertEqual((item["C"], item["nominal_D1_and_Ce"]), (3, 2))

    def test_endpoints_and_crossover(self):
        self.assertEqual(scenario("q1", F(0), 3, 2)["C"], 5)
        self.assertEqual(scenario("q2", F(0), 3, 2)["nominal_D1_and_Ce"], 5)
        for r, difference in ((F(1, 2), F(-1, 2)), (F(2, 3), 0), (F(3, 4), F(1, 4))):
            self.assertEqual(scenario("q2", r, 3, 2)["calibrated_minus_Ce"], difference)
        self.assertEqual(scenario("q2", F(33, 40), 3, 2)["calibrated_first"], "q2")

    def test_grid_size_and_strict_domain(self):
        rows = list(grid())
        self.assertEqual(len(rows), 126)
        self.assertEqual(len({(r["target"], r["usable"], r["c1"], r["c2"]) for r in rows}), 126)
        for row in rows:
            self.assertLessEqual(row["calibrated"], row["c1"] + row["c2"])
        with self.assertRaises(ValueError):
            scenario("q3", F(1), 3, 2)
