import copy
import tempfile
from pathlib import Path
import unittest
from timeline import HERE, build, digest, read


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.diagnosis = read(HERE / "diagnosis.payment.json")
        self.historical = read(HERE / "timeline.historical.input.json")
        self.synthetic = read(HERE / "timeline.synthetic.input.json")

    def build(self, data=None):
        return build(self.synthetic if data is None else data, self.diagnosis)

    def test_historical_gap(self):
        r = self.build(self.historical)
        self.assertEqual(r["classification"], "NO_TRACE_EXPORT")
        self.assertEqual(r["coverage"]["spans"], 0)
        self.assertIsNone(r["rootCause"])
        self.assertEqual(r["allowedActions"], [])

    def test_synthetic_cross_trace_links(self):
        r = self.build()
        self.assertEqual(r["classification"], "SYNTHETIC_ONLY")
        self.assertEqual(r["coverage"], dict(spans=7, traceAliases=4, missingParentTargets=0, missingLinkTargets=0))
        self.assertEqual(len(r["parentEdges"]), 3)
        self.assertEqual(len(r["spanLinks"]), 2)
        self.assertEqual([x["signedTimestampGapMs"] for x in r["sendProcessGaps"]], [59650, 600])
        self.assertIsNone(r["criticalPath"])
        self.assertIsNone(r["customerImpact"])
        self.assertFalse(r["executionAuthorized"])

    def test_no_historical_invention(self):
        self.historical["spans"] = self.synthetic["spans"]
        with self.assertRaises(ValueError):
            self.build(self.historical)

    def test_separate_trial_required(self):
        self.synthetic["trial"] = self.historical["trial"]
        with self.assertRaises(ValueError):
            self.build()

    def test_historical_hash_bound(self):
        self.diagnosis["decision"] = "changed"
        with self.assertRaises(ValueError):
            self.build(self.historical)

    def test_historical_window_bound(self):
        self.historical["windowStart"] = "2026-12-19T21:12:00Z"
        with self.assertRaises(ValueError):
            self.build(self.historical)

    def test_historical_window_independent_of_partial_memory(self):
        self.diagnosis["memorySummaries"][0]["first"] = "2026-12-19T21:13:00Z"
        self.diagnosis["memorySummaries"] = self.diagnosis["memorySummaries"][:1]
        self.historical["diagnosisSha256"] = digest(self.diagnosis)
        self.assertEqual(self.build(self.historical)["classification"], "NO_TRACE_EXPORT")
        self.historical["windowStart"] = "2026-12-19T21:13:00Z"
        with self.assertRaises(ValueError):
            self.build(self.historical)

    def test_historical_without_memory(self):
        self.diagnosis["memorySummaries"] = []
        self.historical["diagnosisSha256"] = digest(self.diagnosis)
        self.assertEqual(self.build(self.historical)["coverage"]["spans"], 0)

    def test_reserved_trial_rejected_with_other_diagnosis(self):
        self.diagnosis["trial"] = "another-trial"
        self.synthetic["trial"] = "m0312-fast-offset"
        with self.assertRaises(ValueError):
            self.build()

    def test_duplicate_keys_at_any_depth_rejected(self):
        examples = ['{"trial":"a","trial":"b"}',
                    '{"spans":[{"span":"s01","span":"s02"}]}',
                    '{"spans":[{"links":[{"trace":"t01","trace":"t02"}]}]}']
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ambiguous.json"
            for example in examples:
                with self.subTest(example=example):
                    path.write_text(example, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        read(path)

    def test_capture_cannot_bind_historical_diagnosis(self):
        self.synthetic["diagnosisSha256"] = self.historical["diagnosisSha256"]
        with self.assertRaises(ValueError):
            self.build()

    def test_duplicate_identity_rejected(self):
        self.synthetic["spans"].append(copy.deepcopy(self.synthetic["spans"][0]))
        with self.assertRaises(ValueError):
            self.build()

    def test_external_component_rejected(self):
        self.synthetic["spans"][0]["component"] = "external-service"
        with self.assertRaises(ValueError):
            self.build()

    def test_raw_trace_id_rejected(self):
        self.synthetic["spans"][0]["trace"] = "0123456789abcdef0123456789abcdef"
        with self.assertRaises(ValueError):
            self.build()

    def test_out_of_window_span_rejected(self):
        self.synthetic["spans"][0]["start"] = "2026-12-19T11:59:59Z"
        with self.assertRaises(ValueError):
            self.build()

    def test_reverse_span_rejected(self):
        self.synthetic["spans"][0]["end"] = "2026-12-19T12:00:00.000Z"
        self.synthetic["spans"][0]["start"] = "2026-12-19T12:00:00.100Z"
        with self.assertRaises(ValueError):
            self.build()

    def test_missing_parent_preserved(self):
        self.synthetic["spans"][1]["parent"] = "s99"
        self.assertEqual(self.build()["coverage"]["missingParentTargets"], 1)

    def test_missing_link_preserved(self):
        self.synthetic["spans"][2]["links"][0]["span"] = "s99"
        r = self.build()
        self.assertEqual(r["coverage"]["missingLinkTargets"], 1)
        self.assertEqual(len(r["sendProcessGaps"]), 1)

    def test_cycle_rejected(self):
        self.synthetic["spans"][0]["parent"] = "s02"
        with self.assertRaises(ValueError):
            self.build()

    def test_negative_gap_never_queue_latency(self):
        self.synthetic["spans"][1]["end"] = "2026-12-19T12:01:00.100Z"
        self.assertEqual(self.build()["sendProcessGaps"][0]["interpretation"], "CLOCK_OR_OVERLAP_UNCERTAIN")

    def test_operator_export_is_not_attested(self):
        self.synthetic["source"] = "OPERATOR_NORMALIZED_EXPORT"
        r = self.build()
        self.assertEqual(r["classification"], "REPORTED_EXPORT_NOT_ATTESTED")
        self.assertFalse(r["transactionCorrelationVerified"])
        self.assertFalse(r["clockSynchronizationVerified"])

    def test_fixtures_reproduce(self):
        self.assertEqual(digest(self.build(self.historical)), digest(read(HERE / "timeline.historical.json")))
        self.assertEqual(digest(self.build()), digest(read(HERE / "timeline.synthetic.json")))


if __name__ == "__main__":
    unittest.main()
