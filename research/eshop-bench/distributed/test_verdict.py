import unittest

from verdict import assess


def batch():
    rows = []
    for key in range(1, 43):
        start = 0 if key <= 36 else 120_017 + (key - 37) * 5000
        rows.append(dict(id=key, released_ms=start, observed_ms=start+500, verified_ms=start+500,
                         cents=19_999, status="Paid", samples=1, transitions=1, effects=1,
                         notifications=1, outbox=1, regressions=0))
    return rows


class VerdictTests(unittest.TestCase):
    def test_deadlines_inclusive_and_independent_of_order(self):
        rows = batch()
        rows[0]["verified_ms"] = 210_000
        rows[-1]["observed_ms"] += 59_500
        rows[-1]["verified_ms"] += 59_500
        verdict = assess(rows[::-1])
        self.assertTrue(verdict["recovered"])
        self.assertEqual(verdict["stable_ms"], 240_000)
        self.assertEqual(verdict["max_witness_ms"], 60_000)
        self.assertEqual(verdict["paid"], 42)

    def test_late_witness_keeps_integrity(self):
        rows = batch()
        rows[36]["observed_ms"] += 59_501
        rows[36]["verified_ms"] += 59_501
        result = assess(rows)
        self.assertEqual(result["max_witness_ms"], 60_001)
        self.assertTrue(result["integrity"])
        self.assertFalse(result["recovered"])
        self.assertIsNone(result["stable_ms"])

    def test_short_stability_keeps_integrity(self):
        rows = batch()
        rows[0]["verified_ms"] = 210_001
        result = assess(rows)
        self.assertTrue(result["integrity"])
        self.assertFalse(result["recovered"])
        self.assertIsNone(result["stable_ms"])

    def test_duplicate_delivery_despite_one_published_payment(self):
        rows = batch()
        rows[16]["samples"] = 2
        self.assertEqual(assess(rows)["invalid_ids"], [17])

    def test_paid_status_cannot_hide_broken_evidence(self):
        for field in ("samples", "transitions", "effects", "notifications", "outbox"):
            for count in (0, 2):
                self._broken({field: count})
        self._broken({"cents": 20_000})
        self._broken({"regressions": 1})
        self._broken({"verified_ms": None})
        self._broken({"observed_ms": None, "verified_ms": None})

    def _broken(self, mutation):
        with self.subTest(mutation=mutation):
            rows = batch()
            rows[1].update(mutation)
            result = assess(rows)
            self.assertEqual(result["invalid_ids"], [2])
            self.assertFalse(result["integrity"])
            self.assertFalse(result["recovered"])
            self.assertEqual(result["paid"], 42)

    def test_unpaid_witness_stays_in_denominator(self):
        rows = batch()
        rows[-1].update(status="StockConfirmed", observed_ms=None, verified_ms=None, transitions=0)
        result = assess(rows)
        self.assertEqual(result["paid"], 41)
        self.assertIsNone(result["max_witness_ms"])
        self.assertFalse(result["recovered"])

    def test_reject_malformed_or_unblinded_order_set(self):
        with self.assertRaises(ValueError):
            assess(batch()[:-1])
        for mutation in ({"id": 2}, {"id": 43}, {"scenario": "hidden"},
                         {"observed_ms": 5}, {"verified_ms": 7}, {"effects": True}, {"outbox": -1}):
            rows = batch()
            rows[-1].update(mutation)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                assess(rows)
