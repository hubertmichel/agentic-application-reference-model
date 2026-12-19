"""Rejouer les observations M03.4 hors ligne."""
import json
import unittest
from pathlib import Path


def read(name):
    return json.loads(Path(__file__).with_name(name).read_text(encoding="utf-8"))


class Propagation(unittest.TestCase):
    def test_graph(self):
        graph = read("deployment.eshop.json")["designer"]
        standard = {"aarm-" + x["name"] for x in read("health.apps.json")
                    if x["impact"] == "Standard"}
        impacted = {"aarm-catalog-api"}
        while True:
            parents = {r["parent"] for r in graph["relationships"]
                       if r["child"] in impacted & standard}
            if parents <= impacted:
                break
            impacted.update(parents)
        names = {x.removeprefix("aarm-") for x in impacted}
        self.assertEqual(names, {"catalog-api", "mobile-bff", "webapp", "catalog-journey"})
        names.remove("catalog-journey")
        names.add("Catalogue eShop")
        observations = read("propagation.json")["observations"]
        self.assertEqual([o["degraded"] for o in observations], [80, 80, 1, 1, 80])
        for o in observations:
            expected = {n: "Degraded" if n in names and o["degraded"] == 1
                        else "Healthy" for n in graph["entities"]}
            self.assertEqual(o["graph"], expected)
            self.assertEqual(o["unhealthy"], 90)
            self.assertTrue(o["visible"] and o["products"])
            self.assertEqual(o["complete"], len(o["memoryPercent"]) == 13)
            self.assertTrue(1 <= o["memoryPercent"]["catalog-api"] < 80)
