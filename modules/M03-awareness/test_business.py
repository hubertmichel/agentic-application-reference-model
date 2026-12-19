import json
import unittest
from pathlib import Path
from business import aggregate
from business_dashboard import generate
from catalog_probe import summarize


class Business(unittest.TestCase):
    def test_pilot(self):
        for failures, state in [(0, "Healthy"), (1, "Degraded"), (5, "Unhealthy"), (0, "Healthy")]:
            rows = [dict(id=i, http=200, ms=400, match=i > failures) for i in range(1, 6)]
            a = aggregate(rows, "2026-12-19T12:00:00Z")
            self.assertEqual((a["Http200"], a["Succeeded"], a["Fast"]), (5, 5-failures, 5-failures))
            self.assertEqual(summarize(list(range(1, 6)), rows)["state"], state)
            self.assertEqual(len(a), 6)
        with self.assertRaises(ValueError):
            aggregate(rows[:-1], "now")

    def test_dashboards(self):
        for version in (False, True):
            path = Path(__file__).with_name("grafana.business" + (".v2" if version else "") + ".json")
            self.assertEqual(json.loads(path.read_text()), generate(version))
            self.assertEqual(path.read_text().count("AarmCatalog_CL"), 6)
            self.assertNotIn("MemoryPercentage", path.read_text())
