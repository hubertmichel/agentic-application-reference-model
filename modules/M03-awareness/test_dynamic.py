import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import azure_full
import dynamic
import graph


class MemoryTests(unittest.TestCase):
    def test_bounds_and_freshness(self):
        now = datetime.now(timezone.utc)
        for value, expected in [(0, "Healthy"), (79.99, "Healthy"), (80, "Degraded"),
                                (89.9, "Degraded"), (90, "Unhealthy"), (None, "Unknown"),
                                (-1, "Unknown"), (float("nan"), "Unknown"), (True, "Unknown")]:
            self.assertEqual(dynamic.classify(value, now, now), expected)
        for age in [-1, 301]:
            self.assertEqual(dynamic.classify(30, now - timedelta(seconds=age), now), "Unknown")
        self.assertEqual(dynamic.classify(50, None, now), "Unknown")
        self.assertEqual(dynamic.classify(50, now - timedelta(minutes=5), now), "Healthy")

    def test_entities(self):
        g = graph.outputs()["application.graph.json"]
        props = [r["properties"] for r in azure_full.reference(g)["resources"]
                 if "impact" in r["properties"] and r["properties"]["displayName"] != "Catalogue eShop"]
        self.assertEqual(dynamic.APPS, [dict(name=p["displayName"], impact=p["impact"],
                                             **p["canvasPosition"]) for p in props])
        self.assertEqual(len(dynamic.APPS), 13)

    def test_dashboard(self):
        dash = json.loads((Path(__file__).parent / "grafana.memory.json").read_text())
        self.assertEqual(dash, dynamic.dashboard())
        self.assertEqual(dash["time"], {"from": "now-5m", "to": "now"})
        for p in dash["panels"]:
            q, = p["targets"]
            m = q["azureMonitor"]
            self.assertEqual(m["resources"][0]["resourceName"], p["title"])
            self.assertEqual((m["metricName"], m["aggregation"], m["timeGrain"]),
                             ("MemoryPercentage", "Average", "PT1M"))
            self.assertEqual([s["value"] for s in p["fieldConfig"]["defaults"]["thresholds"]["steps"]],
                             [None, 80, 90])

    def test_portal(self):
        portal = json.loads((Path(__file__).parent / "grafana.memory.v2.json").read_text())["spec"]
        self.assertEqual(len(portal["elements"]), 13)
        self.assertEqual(portal["timeSettings"]["from"], "now-5m")
        self.assertEqual(portal["timeSettings"]["autoRefresh"], "1m")
        for p in dynamic.dashboard()["panels"]:
            item = portal["elements"][f"panel-{p['id']}"]["spec"]
            self.assertEqual(item["title"], p["title"])
            self.assertEqual(item["vizConfig"]["spec"]["fieldConfig"], p["fieldConfig"])
            query = item["data"]["spec"]["queries"][0]["spec"]["query"]
            self.assertEqual(query["datasource"]["name"], "azure-monitor")
            self.assertEqual(query["spec"]["azureMonitor"], p["targets"][0]["azureMonitor"])
