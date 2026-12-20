import unittest

from compare import compare, MODES
from instrument import PIN
from test_qualification import trial
from test_verdict import batch
from verdict import assess


def sample(mode):
    rows = batch()
    last = {"S3": 130000, "S3-hold": 193000, "S4": 15000}[mode]
    for row in rows:
        if row["id"] <= 36:
            row.update(observed_ms=last, verified_ms=last)
    result = trial(mode)
    result["at240"]["ready"] = 0
    return dict(result, rows=rows, schema="aarm.research.e02.v1", upstream=PIN,
                negative_control="43_StockConfirmed", deviations=[], verdict=assess(rows),
                last_initial_paid_ms=last)


class ComparisonTests(unittest.TestCase):
    def test_require_complete_unique_trial_set(self):
        items = [sample(mode) for mode in MODES]
        self.assertEqual(compare(items[::-1])["hold_minus_scale_ms"], 63000)
        for incomplete in (items[:2], items + items[:1]):
            with self.assertRaises(ValueError):
                compare(incomplete)

    def test_recompute_from_observations(self):
        items = [sample(mode) for mode in MODES]
        items[0]["rows"][1]["effects"] = 2
        with self.assertRaises(ValueError):
            compare(items)
        items[0] = sample("S3")
        items[1]["rows"][36]["released_ms"] -= 500
        with self.assertRaises(ValueError):
            compare(items)
