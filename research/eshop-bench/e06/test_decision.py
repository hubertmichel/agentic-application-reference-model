"""Adversarial transport records and accounting on the actual E01 policy state."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e06.decision import apply_read, classify, decide, due, initial, issued, observe


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.z = initial(issued("Both"))
        self.points = {str(t): dict(ms=t+10, sample_ms=16015, ready=30, paid=3)
                       for t in range(26000, 30000, 1000)}

    def test_ttl_is_inclusive_and_future_is_rejected(self):
        for age, expected in ((45000, "ok"), (45001, "stale"), (-1, "stale")):
            reports = [dict(produced_ms=27000-age, value=True)]
            self.assertEqual(classify("q2", reports, 27000), expected)

    def test_invalid_read_is_charged_once_and_uninformative(self):
        for name, end in (("Delayed", 27000), ("Lost", 28000), ("Conflict", 26000)):
            e = observe("q2", self.z.now, name, self.points)
            z = apply_read(self.z, "q2", e)
            self.assertEqual((z.budget, z.quota, z.now, z.p_clear), (7, 4, end, self.z.p_clear))
            self.assertIsNone(z.get("q2"))
            self.assertNotIn("q2", z.candidates())
            with self.assertRaises(ValueError):
                apply_read(z, "q2", e)
            with self.assertRaises(ValueError):
                apply_read(self.z, "q2", dict(e, outcome="ok"))

    def test_no_early_timeout_or_false_consensus(self):
        e = observe("q2", 25000, "Lost", self.points)
        self.assertIsNone(e["received_ms"])
        with self.assertRaises(ValueError):
            apply_read(self.z, "q2", dict(e, due_ms=27000))
        e = observe("q2", 25000, "Conflict", self.points)
        self.assertEqual(len(e["reports"]), 2)
        self.assertEqual(classify("q2", e["reports"][::-1], 26010), "conflict")
        self.assertEqual(classify("q2", e["reports"][:1] * 2, 26010), "ok")

    def test_only_duration_probe_is_perturbed(self):
        for ms in (7999, 8000):
            point = dict(self.points["26000"], sample_ms=ms)
            audit = {**self.points, "26000": point}
            for regime in ("Nominal", "Delayed", "Lost", "Conflict"):
                e = observe("q1", 25000, regime, audit)
                self.assertEqual((e["due_ms"], e["received_ms"], e["outcome"]), (26000, 26010, "ok"))
                self.assertEqual(e["reports"], [dict(produced_ms=26010, value=[30, 3])])
            slow = ms >= 8000
            nominal = observe("q2", 25000, "Nominal", audit)
            self.assertIs(nominal["reports"][0]["value"], slow)
            conflict = observe("q2", 25000, "Conflict", audit)
            self.assertEqual([r["produced_ms"] for r in conflict["reports"]], [26010, 26010])
            self.assertIs(conflict["reports"][0]["value"], slow)
            self.assertIs(conflict["reports"][1]["value"], not slow)
            delayed = observe("q2", 25000, "Delayed", audit)
            self.assertEqual(delayed["reports"], [dict(produced_ms=-21000, value=True)])
            self.assertEqual(delayed["received_ms"], 27010)
            lost = observe("q2", 25000, "Lost", audit)
            self.assertEqual((lost["due_ms"], lost["received_ms"], lost["reports"]),
                             (28000, None, []))

    def test_failed_duration_probe_does_not_read_through_to_audit(self):
        # Even with a highly informative handler sample, q2 stays unknown.
        for regime in ("Delayed", "Lost", "Conflict"):
            z, plan = decide("D1", lambda q, start: observe(q, start, regime, self.points))
            self.assertEqual(plan["reads"], ["q2", "q1"])
            self.assertIsNone(z.get("q2"))
            self.assertEqual(z.get("q1"), (30, 3))
            self.assertEqual((z.budget, z.quota, plan["action"]), (4, 3, "transfer"))
            self.assertTrue(plan["old_scope_blocked"])

    def test_unregistered_arm_does_not_run(self):
        with self.assertRaises(ValueError):
            decide("other", None)
        with self.assertRaises(ValueError):
            due("q2", 25000, "other")
        with self.assertRaises(ValueError):
            due("q5", 25000, "Lost")
