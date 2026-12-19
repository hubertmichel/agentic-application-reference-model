import copy
import unittest
from diagnosis import HERE, diagnose, digest, read


class DiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.incident = read(HERE.parent / "M03-awareness" / "incident.payment.json")
        self.evidence = read(HERE / "evidence.payment.json")

    def result(self):
        return diagnose(self.incident, self.evidence)

    def test_payment_coverage_and_no_cause(self):
        r = self.result()
        self.assertEqual(r["memoryCoverage"], dict(reportedComponents=6, expectedComponents=6,
                                                    fullWindowComponents=6, reportedPoints=30))
        self.assertIsNone(r["rootCause"])
        self.assertIsNone(r["customerImpact"])
        self.assertFalse(r["chronology"]["instanceVerifiedByAgent"])
        self.assertEqual(r["decision"], "CLASSIFY_EXERCISE")
        self.assertEqual(r["logAnalytics"], "ACCESS_DENIED")
        self.assertEqual(r["allowedActions"], [])
        self.assertIs(r["executionAuthorized"], False)
        self.assertEqual([x["status"] for x in r["hypotheses"]],
                         ["DISFAVORED_BY_REPORTED_MEMORY"]*2 + ["INSUFFICIENT_EVIDENCE"]*2)

    def test_missing_component_is_unknown(self):
        self.evidence["memory"] = [x for x in self.evidence["memory"] if x["component"] != "payment-processor"]
        self.assertEqual(self.result()["hypotheses"][0]["status"], "INSUFFICIENT_EVIDENCE")

    def test_partial_window_not_disfavored(self):
        row = next(x for x in self.evidence["memory"] if x["component"] == "payment-processor")
        row.update(count=1, last=row["first"])
        self.assertEqual(self.result()["hypotheses"][0]["status"], "INSUFFICIENT_EVIDENCE")

    def test_pressure_not_root_cause(self):
        row = next(x for x in self.evidence["memory"] if x["component"] == "payment-processor")
        row["maxPct"] = 91
        self.assertEqual(self.result()["hypotheses"][0]["status"], "COINCIDENT_PRESSURE_ONLY")
        self.assertIsNone(self.result()["rootCause"])

    def test_wrong_incident_hash(self):
        self.incident["coverage"] = [6, 6]
        with self.assertRaises(ValueError):
            self.result()

    def test_wrong_environment(self):
        self.evidence["environment"] = "prod"
        with self.assertRaises(ValueError):
            self.result()

    def test_wrong_trial(self):
        self.evidence["trial"] = "first-test"
        with self.assertRaises(ValueError):
            self.result()

    def test_wrong_mode(self):
        self.evidence["alertMode"] = "LIVE"
        with self.assertRaises(ValueError):
            self.result()

    def test_outside_window(self):
        self.evidence["memory"][0]["last"] = self.evidence["windowEnd"]
        with self.assertRaises(ValueError):
            self.result()

    def test_duplicate_component(self):
        self.evidence["memory"].append(copy.deepcopy(self.evidence["memory"][0]))
        with self.assertRaises(ValueError):
            self.result()

    def test_external_component(self):
        self.evidence["memory"][0]["component"] = "redis"
        with self.assertRaises(ValueError):
            self.result()

    def test_boolean_measurement_rejected(self):
        self.evidence["memory"][0].update(minPct=True)
        with self.assertRaises(ValueError):
            self.result()

    def test_false_claim_of_verification(self):
        self.evidence["alertInstance"] = "VERIFIED"
        with self.assertRaises(ValueError):
            self.result()

    def test_live_label_remains_unverified(self):
        self.incident["alert"]["mode"] = "LIVE"
        self.evidence["alertMode"] = "LIVE"
        self.evidence["incidentSha256"] = digest(self.incident)
        self.assertEqual(self.result()["decision"], "HOLD_FOR_MORE_EVIDENCE")
        self.assertIsNone(self.result()["customerImpact"])

    def test_reproducible_fixture(self):
        self.assertEqual(digest(self.result()), digest(read(HERE / "diagnosis.payment.json")))


if __name__ == "__main__":
    unittest.main()
