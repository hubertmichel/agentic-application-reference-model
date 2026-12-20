import json
from pathlib import Path
import tempfile
import unittest

from provenance import ACCEPTANCE, DECISION, DIAGNOSIS, INCIDENT, SLO, load_context


ROOT = Path(__file__).resolve().parents[2]


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in (INCIDENT, DECISION, SLO, DIAGNOSIS, ACCEPTANCE):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())

    def test_reference_is_not_a_measurement_or_mandate(self):
        context = load_context(self.root)
        self.assertEqual(context["scope"], "HISTORICAL_SIMULATION_CONTEXT_ONLY")
        self.assertEqual(context["journey"], "payment")
        self.assertEqual(context["historicalTrial"], "m0312-fast-offset")
        self.assertEqual(context["eshopRevision"], "f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd")
        self.assertEqual(context["secondarySloReferenceOnly"]["deadlineMs"], 180000)
        self.assertIsNone(context["rootCause"])
        self.assertIsNone(context["customerImpact"])
        self.assertIs(context["executionAuthorized"], False)
        self.assertEqual(context["allowedActions"], [])

    def test_drift_in_each_source_is_rejected(self):
        for name, key, value in (
            (INCIDENT, "customerImpact", "reported"),
            (DECISION, "executionAuthorized", True),
            (SLO, "version", "another"),
            (DIAGNOSIS, "rootCause", "confirmed"),
            (ACCEPTANCE, "allowedActions", ["SCALE"]),
        ):
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes()
                record = json.loads(original)
                record[key] = value
                path.write_text(json.dumps(record), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_context(self.root)
                path.write_bytes(original)

    def test_missing_ambiguous_or_redirected_record(self):
        path = self.root / DECISION
        path.unlink()
        with self.assertRaises(ValueError):
            load_context(self.root)
        path.write_text('{"executionAuthorized":true,"executionAuthorized":false}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            load_context(self.root)
        path.unlink()
        try:
            path.symlink_to(ROOT / DECISION)
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaisesRegex(ValueError, "redirected"):
            load_context(self.root)
