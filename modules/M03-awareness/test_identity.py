import tempfile
import unittest
from pathlib import Path

import identity as app


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.graph = app.read(app.MODULES / app.MAP)
        self.snapshot = app.read(app.MODULES / app.BASELINE)
        self.pin = (app.MODULES / app.PIN).read_text().strip()

    def build(self):
        return app.build(self.pin, self.graph, self.snapshot)

    def test_committed_files(self):
        app.check(app.MANIFEST, self.build())
        app.check(app.SCHEMA, app.schema())

    def test_evidence_is_not_live(self):
        result = self.build()
        self.assertEqual(result["runtime"], {"current_health": "unknown",
                                             "deployed_revision": None})
        self.assertEqual(result["allowed_actions"], [])

    def test_stable_and_minimal(self):
        self.graph["nodes"].reverse()
        self.graph["nodes"][0]["extra"] = "excluded"
        self.snapshot["extra"] = "excluded"
        self.assertEqual(self.build(), app.read(app.MANIFEST))

    def test_revision(self):
        self.pin = "0" * 40
        self.assertRaises(ValueError, self.build)

    def test_duplicate_component(self):
        self.graph["nodes"][0]["id"] = self.graph["nodes"][1]["id"]
        self.assertRaises(ValueError, self.build)

    def test_map_scope(self):
        self.graph["classification"] = "observed"
        self.assertRaises(ValueError, self.build)

    def test_snapshot_scope(self):
        for key, value in [("region", "eastus"), ("app_count", 12), ("window_utc", {}),
                           ("traces", "measured"), ("platform_baseline_passed", False)]:
            with self.subTest(key=key):
                self.snapshot = app.read(app.MODULES / app.BASELINE)
                self.snapshot[key] = value
                self.assertRaises(ValueError, self.build)

    def test_modified_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "copy.json"
            for key, value in [("allowed_actions", ["restart"]), ("runtime", {}),
                               ("unexpected", True), ("application_id", "other")]:
                target.write_text(app.encode({**self.build(), key: value}))
                self.assertRaises(ValueError, app.check, target, self.build())

    def test_duplicate_field(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "copy.json"
            target.write_text('{"id":"a","id":"b"}')
            self.assertRaises(ValueError, app.read, target)
