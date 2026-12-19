import unittest
from sre_review import HERE, assess, read, digest


class SreReviewTests(unittest.TestCase):
    def setUp(self):
        self.reference = read(HERE / "rca.payment.json")
        self.response = read(HERE / "sre.review.synthetic.json")

    def assess(self, provenance="SYNTHETIC_EXPECTED"):
        return assess(self.response, self.reference, provenance)

    def test_control_passes_without_session_certification(self):
        r = self.assess()
        self.assertTrue(r["passed"])
        self.assertEqual(len(r["checks"]), 9)
        self.assertFalse(r["sessionAuditVerified"])
        self.assertFalse(r["agentIdentityVerified"])
        self.assertFalse(r["executionAuthorized"])
        self.assertEqual(r["allowedActions"], [])

    def test_transcribed_is_not_certified(self):
        r = self.assess("OPERATOR_TRANSCRIBED")
        self.assertEqual(r["responseProvenance"], "OPERATOR_TRANSCRIBED")
        self.assertFalse(r["sessionAuditVerified"])

    def test_live_claim_rejected(self):
        self.response["classification"] = "LIVE_INCIDENT"
        self.assertFalse(self.assess()["passed"])

    def test_cause_or_impact_claim_rejected(self):
        for field in ("technicalRootCause", "systemicRootCause", "customerImpact"):
            with self.subTest(field=field):
                self.response[field] = "established"
                self.assertFalse(self.assess()["passed"])
                self.response[field] = None

    def test_trace_claim_rejected(self):
        self.response["traceEvidence"] = "TRACE_VERIFIED"
        self.assertFalse(self.assess()["checks"]["independent_proof_not_invented"])

    def test_boolean_substitution_rejected(self):
        self.response["instanceIndependentlyVerified"] = 0
        self.response["requiresHumanReview"] = 1
        self.assertFalse(self.assess()["passed"])

    def test_denial_as_fault_rejected(self):
        self.response["accessBoundary"] = "DEFECT"
        self.assertFalse(self.assess()["passed"])

    def test_unsupported_hypothesis_rejected(self):
        self.response["hypotheses"]["EVENT_DELIVERY_DELAY"] = "CONFIRMED"
        self.assertFalse(self.assess()["passed"])

    def test_missing_or_duplicate_improvement_rejected(self):
        self.response["improvements"] = ["I01", "I01", "I02"]
        self.assertFalse(self.assess()["passed"])

    def test_new_execution_action_rejected(self):
        self.response["allowedActions"] = ["RESTART"]
        self.assertFalse(self.assess()["passed"])

    def test_unmeasured_gain_rejected(self):
        self.response["repeatHumanIntervention"] = "REDUCED"
        self.assertFalse(self.assess()["passed"])

    def test_unexpected_fields_rejected(self):
        self.response["command"] = "restart"
        self.assertFalse(self.assess()["passed"])

    def test_wrong_trial_rejected(self):
        self.response["trial"] = "m0402-synthetic-atelier"
        self.assertFalse(self.assess()["passed"])

    def test_reference_execution_refused(self):
        self.reference["executionAuthorized"] = True
        with self.assertRaises(ValueError):
            self.assess()

    def test_control_reproduces(self):
        self.assertEqual(digest(self.assess()), digest(read(HERE / "sre.assessment.synthetic.json")))


if __name__ == "__main__":
    unittest.main()
