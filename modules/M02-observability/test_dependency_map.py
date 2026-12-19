import json
from pathlib import Path
import unittest

ROOT = Path(__file__).parent

class DependencyMapTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((ROOT / "dependency-map.json").read_text())
        self.ids = {node["id"] for node in self.model["nodes"]}

    def test_inventory(self):
        self.assertEqual(len(self.model["nodes"]), 13)
        self.assertEqual(len(self.ids), 13)
        self.assertEqual({n["id"] for n in self.model["nodes"] if n["kind"] == "infrastructure"},
                         {"postgres", "redis", "eventbus"})

    def test_dependencies(self):
        edges = self.model["dependencies"]
        self.assertEqual(len(edges), 25)
        self.assertEqual(len({(e["source"], e["target"]) for e in edges}), 25)
        for group in ("dependencies", "callback_configuration", "startup_waits"):
            for edge in self.model[group]:
                self.assertIn(edge["source"], self.ids)
                self.assertIn(edge["target"], self.ids)
                self.assertNotEqual(edge["source"], edge["target"])

    def test_semantics(self):
        self.assertEqual(self.model["classification"], "declared_not_observed")
        self.assertEqual(self.model["runtime_trace_validation"], "not_measured")
        self.assertEqual(len(self.model["callback_configuration"]), 5)
        self.assertEqual(len(self.model["startup_waits"]), 10)
        self.assertEqual({e["detail"] for e in self.model["dependencies"]
                          if e["kind"] == "database"}, set(self.model["logical_databases"]))

if __name__ == "__main__":
    unittest.main()
