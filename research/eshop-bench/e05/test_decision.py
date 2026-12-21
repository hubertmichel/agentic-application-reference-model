"""Adversarial transport records and accounting on the actual E01 policy state."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e05.decision import apply_read, classify, decide, due, initial, issued, observe


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.z = initial(issued("Both"))
        self.points = {str(t): dict(ms=t+10, sample_ms=16015, ready=30, paid=3)
                       for t in range(26000, 30000, 1000)}

    def test_ttl_is_inclusive_and_future_is_rejected(self):
        for age, expected in ((45000, "ok"), (45001, "stale"), (-1, "stale")):
            reports = [dict(produced_ms=27000-age, value=[30, 3])]
            self.assertEqual(classify("q1", reports, 27000), expected)

    def test_invalid_read_is_charged_once_and_uninformative(self):
        for name, end in (("Delayed", 27000), ("Lost", 28000), ("Conflict", 26000)):
            e = observe("q1", self.z.now, name, self.points)
            z = apply_read(self.z, "q1", e)
            self.assertEqual((z.budget, z.quota, z.now, z.p_clear), (6, 4, end, self.z.p_clear))
            self.assertIsNone(z.get("q1"))
            self.assertNotIn("q1", z.candidates())
            with self.assertRaises(ValueError):
                apply_read(z, "q1", e)
            with self.assertRaises(ValueError):
                apply_read(self.z, "q1", dict(e, outcome="ok"))

    def test_no_early_timeout_or_false_consensus(self):
        e = observe("q1", 25000, "Lost", self.points)
        self.assertIsNone(e["received_ms"])
        with self.assertRaises(ValueError):
            apply_read(self.z, "q1", dict(e, due_ms=27000))
        e = observe("q1", 25000, "Conflict", self.points)
        self.assertEqual(len(e["reports"]), 2)
        self.assertEqual(classify("q1", e["reports"][::-1], 26010), "conflict")
        self.assertEqual(classify("q1", e["reports"][:1] * 2, 26010), "ok")

    def test_unregistered_arm_does_not_run(self):
        with self.assertRaises(ValueError):
            decide("other", None)
        with self.assertRaises(ValueError):
            due("q1", 25000, "other")
        with self.assertRaises(ValueError):
            due("q5", 25000, "Lost")
