import unittest

from decision import decide, initial, issued, project
from test_compare import block, sample
from e04.qualification import deviations


class DecisionTests(unittest.TestCase):
    def test_ttl_boundaries(self):
        for age in (44999, 45000, 45001):
            z = initial(dict(q1=25000-age, q2=25000-age))
            for q in ("q1", "q2"):
                self.assertEqual(z.get(q) is None, age > 45000)

    def test_actual_probes_only(self):
        for item in block():
            calls = []
            def read(q, at):
                calls.append((q, at))
                point = item["audit27"] if at == 27000 else dict(
                    item["at26"], sample_ms=item["audit_sample_ms"])
                return project(q, point)
            z, plan = decide(item["policy"], item["issued_ms"], read)
            expected = item["plan"]
            self.assertEqual(calls, [(q, 26000 + 1000*i) for i, q in enumerate(expected["reads"])])
            for key in ("first", "reads", "first_cost", "action"):
                self.assertEqual(plan[key], expected[key])
            self.assertTrue(plan["old_scope_blocked"])
            self.assertEqual(z.budget, 9-expected["first_cost"])

    def test_reject_relabeling_wrong_ages_and_missed_injection(self):
        case = sample("S4", "Both", "C")
        for change in (dict(policy="Ce"), dict(freshness="Fresh"), dict(audit_sample_ms=499),
                       dict(audit27=dict(case["audit27"], ms=28000))):
            self.assertTrue(deviations(dict(case, **change)))

    def test_gate_records_the_real_check_time(self):
        for age in ("Fresh", "Q1", "Both"):
            item = sample("S3", age, "C")
            self.assertEqual(deviations(item), [])
            # Five consumers could still connect within their own 19 s window.
            item["five_consumers_ms"] += 5000
            item["plan"]["q5_ms"] += 2000
            self.assertTrue(deviations(item))
        item = sample("S4", "Both", "D1")
        item["plan"]["q5_ms"] = 37000
        self.assertTrue(deviations(item))

    def test_unsupported_arms(self):
        with self.assertRaises(ValueError):
            issued("unknown")
        with self.assertRaises(ValueError):
            decide("A", issued("Both"), None)
        with self.assertRaises(ValueError):
            decide("D1", dict(q1=-21001, q2=0), None)
