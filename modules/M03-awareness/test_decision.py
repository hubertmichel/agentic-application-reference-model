import copy
import unittest
from decision import HERE, propose, read, record_review

AT = "2026-12-19T22:25:00Z"


class GovernedDecisionTests(unittest.TestCase):
    def setUp(self):
        self.packet = read(HERE / "incident.payment.json")
        self.proposal = propose(self.packet, AT)

    def test_simulation_classifies_without_action(self):
        self.assertEqual(self.proposal["recommendation"], "CLASSIFY_EXERCISE")
        self.assertEqual(self.proposal["allowedActions"], [])
        self.assertFalse(self.proposal["executionAuthorized"])

    def test_live_holds_even_if_label_is_live(self):
        self.packet["alert"]["mode"] = "LIVE"
        self.assertEqual(propose(self.packet, AT)["recommendation"], "HOLD_FOR_MORE_EVIDENCE")

    def test_outside_scope(self):
        self.packet["alert"]["environment"] = "prod"
        with self.assertRaises(ValueError):
            propose(self.packet, AT)

    def test_packet_with_action_refused(self):
        self.packet["allowedActions"] = ["restart"]
        with self.assertRaises(ValueError):
            propose(self.packet, AT)

    def test_unsupported_causal_claim_refused(self):
        self.packet["rootCause"] = "payment-processor"
        with self.assertRaises(ValueError):
            propose(self.packet, AT)

    def test_accept_and_reject_neither_authorizes_execution(self):
        for disposition in ("ACCEPT_RECOMMENDATION", "REJECT_RECOMMENDATION"):
            receipt = record_review(self.packet, self.proposal, disposition, "2026-12-19T22:26:00Z")
            self.assertEqual(receipt["disposition"], disposition)
            self.assertEqual(receipt["allowedActions"], [])
            self.assertFalse(receipt["executionAuthorized"])
            self.assertFalse(receipt["reviewerIdentityVerified"])

    def test_expired_review(self):
        with self.assertRaises(ValueError):
            record_review(self.packet, self.proposal, "ACCEPT_RECOMMENDATION", "2026-12-19T22:55:00Z")

    def test_changed_evidence(self):
        self.packet["coverage"] = [6, 6]
        with self.assertRaises(ValueError):
            record_review(self.packet, self.proposal, "ACCEPT_RECOMMENDATION", AT)

    def test_changed_proposal(self):
        changed = copy.deepcopy(self.proposal)
        changed["allowedActions"] = ["restart"]
        with self.assertRaises(ValueError):
            record_review(self.packet, changed, "ACCEPT_RECOMMENDATION", AT)

    def test_boolean_integer_substitution_refused(self):
        for field, value in (("requiresHumanReview", 1), ("executionAuthorized", 0)):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.proposal)
                changed[field] = value
                with self.assertRaises(ValueError):
                    record_review(self.packet, changed, "ACCEPT_RECOMMENDATION", AT)

    def test_ambiguous_decision(self):
        with self.assertRaises(ValueError):
            record_review(self.packet, self.proposal, "OK", AT)

    def test_future_incident(self):
        with self.assertRaises(ValueError):
            propose(self.packet, "2026-12-19T21:15:00Z")


if __name__ == "__main__":
    unittest.main()
