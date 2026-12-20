import unittest

from controller import decide
from qualification import deviations


def trial(mode):
    fast, add = mode == "S4", mode == "S3"
    q = dict(consumers=3, ready=0 if fast else 30, paid=36 if fast else 3,
             successes=36 if fast else 3)
    return dict(mode=mode, revision_change_ms=8000, notice_ms=9000,
                at25=dict(ms=25000, **q), at26=dict(ms=26000, **q),
                plan=decide(503 if fast else 16011)[1],
                request_ms=26000 if add else None, response_ms=36000 if add else None,
                five_consumers_ms=39100 if add else None,
                at240=dict(consumers=5 if add else 3, ms=240004))


class QualificationTests(unittest.TestCase):
    def test_delivery_is_separate_from_recovery(self):
        for mode in ("S3", "S3-hold", "S4"):
            row = trial(mode)
            self.assertEqual(deviations(row), [])
            row["at25"]["ready"] = 17
            self.assertTrue(deviations(row))

    def test_reject_missed_injection_or_early_response(self):
        for values in (dict(mode="S4"), dict(response_ms=35000),
                       dict(five_consumers_ms=None), dict(notice_ms=10000)):
            self.assertTrue(deviations(dict(trial("S3"), **values)))
        row = trial("S4")
        row["plan"]["sample_ms"] = 6500
        self.assertIn("unqualified service time", deviations(row))

    def test_reject_misdirected_intervention(self):
        for mode in ("S4", "S3-hold"):
            self.assertTrue(deviations(dict(trial(mode), request_ms=26000)))
            row = trial(mode)
            row["at240"]["consumers"] = 5
            self.assertTrue(deviations(row))
