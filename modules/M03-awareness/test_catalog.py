import json
import unittest
from pathlib import Path
from catalog_probe import summarize


class Catalogue(unittest.TestCase):
    def test_denominator(self):
        rows = [dict(id=i, http=h, match=m, ms=t) for i, (h, m, t) in enumerate([
            (200, True, 2000), (200, True, 2001), (200, False, 120),
            (503, True, 50), (200, True, 10000), (None, False, 10000)])]
        self.assertEqual(summarize(list(range(6)), rows),
                         dict(n=6, success=2, fast=1, state="Degraded"))
        self.assertEqual(summarize([0], rows[:1])["state"], "Healthy")
        self.assertEqual(summarize([2], rows[2:3])["state"], "Unhealthy")

    def test_missing_duplicate_empty(self):
        for starts, rows in [([], []), ([1], []), ([1, 2], [{"id": 1}] * 2)]:
            self.assertIsNone(summarize(starts, rows)["fast"])

    def test_browser_series_is_separate(self):
        data = json.loads(Path(__file__).with_name("catalog.observed.json").read_text())
        self.assertEqual(data["pilot"]["result"], "selector_case_timeout")
        self.assertEqual(len(data["attempts"]), 5)
        for r in data["attempts"]:
            self.assertTrue(r["match"] and r["anonymous"])
            self.assertIsNone(r["http"])
            self.assertLessEqual(r["ms"], 2000)
