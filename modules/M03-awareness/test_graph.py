import csv
import io
import unittest

import graph
import identity as app


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.files = graph.outputs()
        self.g = self.files["application.graph.json"]
        self.source = app.read(app.MODULES / app.MAP)

    def test_artifacts_match(self):
        for name, value in self.files.items():
            app.check(app.HERE / name, value)

    def test_order_and_scope(self):
        self.source["dependencies"].reverse()
        self.assertEqual(graph.graph(app.expected(), self.source), self.g)
        self.assertEqual((len(self.g["nodes"]), len(self.g["edges"])), (13, 25))
        self.assertEqual(self.g["current_health"], "unknown")

    def test_reject_bad_edges(self):
        for changes in ({"source": "missing"}, {"target": "identity-api"},
                        {"kind": "wait"}, {"detail": "=x"}):
            with self.subTest(changes=changes):
                source = app.read(app.MODULES / app.MAP)
                source["dependencies"][0].update(changes)
                self.assertRaises(ValueError, graph.graph, app.expected(), source)
        self.source["dependencies"][1] = self.source["dependencies"][0]
        self.assertRaises(ValueError, graph.graph, app.expected(), self.source)

    def test_postgres(self):
        r = graph.impact(self.g, "postgres")
        self.assertEqual(r["direct"], ["catalog-api", "identity-api", "order-processor",
                                       "ordering-api", "webhooks-api"])
        self.assertEqual(r["indirect"], ["basket-api", "mobile-bff", "webapp", "webhooksclient"])
        self.assertEqual(r["possible_paths"]["webapp"], list(graph.CATALOG))
        self.assertFalse(r["observed_incident"])

    def test_cycle_and_missing_node(self):
        self.g["edges"].append({"source": "postgres", "target": "catalog-api"})
        self.assertNotIn("postgres", graph.impact(self.g, "postgres")["possible_paths"])
        self.assertRaises(ValueError, graph.impact, self.g, "unknown")

    def test_catalog_guard(self):
        for edge in self.g["edges"]:
            if edge["detail"] == "catalogdb":
                edge["detail"] = "otherdb"
        self.assertRaises(ValueError, graph.azure, self.g)

    def test_arm(self):
        resources = self.files["azure.catalog.arm.json"]["resources"]
        self.assertEqual(len(resources), 8)
        self.assertEqual([x["type"].split("/")[-1] for x in resources],
                         ["entities"] * 4 + ["relationships"] * 4)
        self.assertEqual(resources[0]["properties"]["impact"], "Suppressed")
        chain = ["[parameters('rootEntityName')]", "aarm-catalog-journey",
                 "aarm-webapp", "aarm-catalog-api", "aarm-postgres"]
        for i, link in enumerate(resources[4:]):
            self.assertEqual(link["properties"], dict(parentEntityName=chain[i],
                                                      childEntityName=chain[i+1]))
            self.assertEqual(len(link["dependsOn"]), 2 if i else 1)

    def test_grafana(self):
        panels = self.files["grafana.dashboard.json"]["panels"]
        self.assertEqual(len(panels), 2)
        for i, panel in enumerate(panels):
            self.assertEqual(panel["type"], "nodeGraph")
            frames = {t["refId"]: list(csv.DictReader(io.StringIO(t["csvContent"])))
                      for t in panel["targets"]}
            ids = {n["id"] for n in frames["nodes"]}
            edges = frames["edges"]
            self.assertEqual((len(ids), len(edges)), [(13, 25), (10, 9)][i])
            self.assertEqual(len({e["id"] for e in edges}), len(edges))
            self.assertTrue(all({e["source"], e["target"]} <= ids for e in edges))
            pairs = {(e["source"], e["target"]) for e in self.g["edges"]}
            self.assertTrue(all((e["source"], e["target"]) in pairs for e in edges))
