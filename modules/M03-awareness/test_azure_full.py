import unittest

import azure_full
import graph
from check_bicep import normalize


class FullHealth(unittest.TestCase):
    def setUp(self):
        self.g = graph.outputs()["application.graph.json"]
        self.full = azure_full.reference(self.g)

    def test_preserve_and_extend(self):
        old = normalize(graph.azure(self.g))
        new = normalize(self.full)
        self.assertEqual({key: new[key] for key in old}, old)
        self.assertEqual(len(new.keys() - old.keys()), 37)
        for key in new.keys() - old.keys():
            if new[key]["type"].endswith("/entities"):
                self.assertEqual(new[key]["properties"]["impact"], "Suppressed")

    def test_graph(self):
        nodes = {"aarm-" + n["id"] for n in self.g["nodes"]}
        links = [(r["properties"]["parentEntityName"], r["properties"]["childEntityName"])
                 for r in self.full["resources"] if r["type"].endswith("/relationships")]
        self.assertEqual(len(links), 31)
        self.assertEqual(len(set(links)), 31)
        self.assertEqual({(a, b) for a, b in links if a in nodes},
                         {("aarm-" + e["source"], "aarm-" + e["target"]) for e in self.g["edges"]})
        root = "[parameters('rootEntityName')]"
        seen = {root}
        for _ in range(len(links)):
            seen.update(b for a, b in links if a in seen)
        self.assertEqual(seen, nodes | {root, "aarm-catalog-journey"})

    def test_cycle(self):
        edge = next(e for e in self.g["edges"] if e["source"] == "identity-api")
        edge["target"] = "ordering-api"
        with self.assertRaisesRegex(ValueError, "cycle"):
            azure_full.reference(self.g)
