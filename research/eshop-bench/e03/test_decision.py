import unittest

from decision import decide, second_cycle
from qualification import deviations
from test_compare import sample


class PolicyTests(unittest.TestCase):
    def test_expired_grant_and_policy_visibility(self):
        for policy in ("C", "Ce", "D1"):
            for duration in (500, 16011):
                reads = []
                z, plan = decide(policy, lambda: reads.append(True) or duration)
                probe = policy == "D1"
                self.assertEqual(len(reads), int(probe))
                self.assertEqual(plan["sample_ms"], duration if probe else None)
                self.assertEqual(plan["action"], "abandon" if probe and duration < 8000 else "renew")
                self.assertEqual(plan["read_cost"], 2 * int(probe))
                self.assertEqual(z.now, 26000 if probe else 25000)
                self.assertTrue(plan["old_scope_blocked"])

    def test_refuse_late_or_wrong_scope(self):
        for policy in ("D1", "C", "Ce"):
            z, _ = decide(policy, lambda: 16004)
            at = z.now + 11000
            self.assertTrue(second_cycle(z, "r8", True, at))
            for args in (("r7", True, at), ("r8", False, at),
                         ("r8", True, at-1), ("r8", True, at+2000)):
                self.assertFalse(second_cycle(z, *args))

    def test_isolate_failed_injection_and_unexpected_action(self):
        s = sample("S4", "C")
        self.assertEqual(deviations(s), [])
        self.assertTrue(deviations(dict(s, audit_sample_ms=499)))
        self.assertTrue(deviations(dict(s, five_consumers_ms=None)))
        s = sample("S3-hold", "Ce")
        self.assertTrue(deviations(dict(s, request_ms=25001)))
        s["plan"]["sample_ms"] = 16005
        self.assertTrue(deviations(s))

    def test_invalid_inputs(self):
        for bad in (0, None, True, 1.1):
            with self.assertRaises(ValueError):
                decide("D1", lambda: bad)
        with self.assertRaises(ValueError):
            decide("other", lambda: 500)
