import unittest
from rca import HERE, M03, build, digest, read
from diagnosis import diagnose


class DoubleRcaTests(unittest.TestCase):
    def setUp(self):
        self.incident = read(M03 / "incident.payment.json")
        self.evidence = read(HERE / "evidence.payment.json")
        self.capture = read(HERE / "timeline.historical.input.json")
        self.burn = read(M03 / "burn.observed.json")

    def build(self):
        return build(self.incident, self.evidence, self.capture, self.burn)

    def rebind(self):
        self.evidence["incidentSha256"] = digest(self.incident)
        self.capture["diagnosisSha256"] = digest(diagnose(self.incident, self.evidence))

    def test_double_rca_separates_trigger_and_unknown_cause(self):
        r = self.build()
        self.assertEqual(r["classification"], "SIMULATION_EXERCISE_ONLY")
        self.assertEqual(r["technicalRca"]["exerciseTrigger"], "KQL_SIMULATION_REPORTED_IN_M03_12")
        self.assertIsNone(r["technicalRca"]["rootCause"])
        self.assertIsNone(r["technicalRca"]["customerImpact"])
        self.assertIsNone(r["systemicRca"]["rootCause"])
        self.assertEqual(r["systemicRca"]["autonomyOutcome"], "NOT_TESTED")
        self.assertEqual(r["systemicRca"]["repeatHumanIntervention"], "NOT_MEASURED")

    def test_denial_is_boundary_not_defect(self):
        findings = {f["id"]: f for f in self.build()["systemicRca"]["findings"]}
        self.assertEqual(findings["G04"]["state"], "DELIBERATE_BOUNDARY")
        self.assertEqual(findings["G04"]["finding"], "READ_ACCESS_DENIED_AND_RESPECTED")

    def test_not_queried_is_not_a_denial(self):
        self.evidence["logAnalytics"] = "NOT_QUERIED"
        self.rebind()
        findings = {f["id"]: f for f in self.build()["systemicRca"]["findings"]}
        self.assertEqual(findings["G04"]["finding"], "LOG_ACCESS_NOT_TESTED")

    def test_backlog_traceability_and_no_execution(self):
        r = self.build()
        ids = {f["id"] for f in r["systemicRca"]["findings"]}
        self.assertEqual(set().union(*(set(i["addresses"]) for i in r["improvementBacklog"])), ids)
        self.assertTrue(all(i["acceptance"] for i in r["improvementBacklog"]))
        self.assertTrue(r["closure"]["requiresHumanReview"])
        self.assertIs(r["executionAuthorized"], False)
        self.assertEqual(r["allowedActions"], [])

    def test_synthetic_timeline_not_historical(self):
        self.capture = read(HERE / "timeline.synthetic.input.json")
        with self.assertRaises(ValueError):
            self.build()

    def test_live_label_distinct(self):
        self.incident["alert"]["mode"] = "LIVE"
        self.evidence["alertMode"] = "LIVE"
        self.rebind()
        with self.assertRaises(ValueError):
            self.build()

    def test_other_trial_rejected(self):
        self.incident["alert"]["trial"] = "another-trial"
        self.evidence["trial"] = "another-trial"
        self.capture["trial"] = "another-trial"
        self.rebind()
        with self.assertRaises(ValueError):
            self.build()

    def test_first_exercise_not_substituted(self):
        self.burn["alertExercise"]["anchor"] = self.burn["viewsExercise"]["anchor"]
        with self.assertRaises(ValueError):
            self.build()

    def test_alert_time_mismatch(self):
        self.burn["alertExercise"]["fired"] = "21:15Z"
        with self.assertRaises(ValueError):
            self.build()

    def test_orders_or_fake_ingestion_rejected(self):
        for field in ("orders", "simulatedRowsIngested", "externalNotifications"):
            with self.subTest(field=field):
                original = self.burn["limits"][field]
                self.burn["limits"][field] = 1
                with self.assertRaises(ValueError):
                    self.build()
                self.burn["limits"][field] = original

    def test_boolean_counts_rejected(self):
        self.burn["limits"]["orders"] = False
        with self.assertRaises(ValueError):
            self.build()
        self.burn["limits"]["orders"] = 0
        self.incident["severity"] = True
        self.rebind()
        with self.assertRaises(ValueError):
            self.build()

    def test_restoration_uncertain_rejected(self):
        self.burn["restored"]["exercise"] = True
        with self.assertRaises(ValueError):
            self.build()

    def test_coincident_pressure_not_cause(self):
        self.evidence["memory"][4]["maxPct"] = 91
        self.rebind()
        r = self.build()
        self.assertEqual(r["technicalRca"]["hypotheses"][0]["status"], "COINCIDENT_PRESSURE_ONLY")
        self.assertIsNone(r["technicalRca"]["rootCause"])

    def test_changed_evidence_requires_rebinding(self):
        self.evidence["memory"][0]["maxPct"] = 90
        with self.assertRaises(ValueError):
            self.build()

    def test_fixture_reproduces(self):
        self.assertEqual(digest(self.build()), digest(read(HERE / "rca.payment.json")))


if __name__ == "__main__":
    unittest.main()
