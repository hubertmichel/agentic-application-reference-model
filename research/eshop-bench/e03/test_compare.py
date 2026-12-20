"""Synthetic trials exercise the comparison, never the reported measurements."""
import json
from pathlib import Path
import tempfile
import unittest

from compare import compare, from_files, MODES, POLICIES
from distributed.instrument import PIN
from distributed.verdict import assess
from plant import schedule


def sample(mode, policy):
    clear, probe = mode == "S4", policy == "D1"
    renew = not (probe and clear)
    apply = renew and mode != "S3-hold"
    decision = 26004 if probe else 25004
    five = decision + 12400 if apply else None
    q = dict(consumers=3, ready=0 if clear else 30, paid=36 if clear else 3,
             successes=36 if clear else 3)
    plan = dict(first="q2" if probe else "renew", sample_ms=(500 if clear else 16020) if probe else None,
                old_scope_blocked=True, action="renew" if renew else "abandon",
                decision_ms=decision, compute_ns=1000, read_cost=2 * (probe + apply), q5=apply)
    rows = [dict(id=o.key, released_ms=o.release, observed_ms=o.finish, verified_ms=o.finish,
                 cents=19999, samples=1, status="Paid", transitions=1, effects=1,
                 notifications=1, outbox=1, regressions=0) for o in schedule(clear, five)]
    return dict(block="test-1", policy=policy, mode=mode, schema="aarm.research.e03.v1",
                clock="monotonic_ms", upstream=PIN, negative_control="43_StockConfirmed",
                audit_sample_ms=500 if clear else 16020,
                revision_change_ms=8000, notice_ms=9000, plan=plan, deviations=[],
                at25=dict(ms=25000, **q), at26=dict(ms=26000, **q),
                request_ms=decision if apply else None, response_ms=decision + 10000 if apply else None,
                five_consumers_ms=five, last_initial_paid_ms=max(r["observed_ms"] for r in rows[:36]),
                at240=dict(consumers=5 if apply else 3, ms=240004, ready=0, paid=42, successes=42),
                rows=rows, verdict=assess(rows))


def block():
    return [sample(m, p) for m in MODES for p in POLICIES]


class ComparisonTests(unittest.TestCase):
    def test_signed_contrasts_and_no_imputation(self):
        report = compare(reversed(block()))
        for key in ("D1-C", "D1-Ce"):
            slow = report["contrasts"]["S3"][key]
            self.assertEqual((slow["decision_ms"], slow["read_cost"]), (1000, 2))
            fast = report["contrasts"]["S4"][key]
            self.assertEqual((fast["avoidable_requests"], fast["avoidable_scale_outs"]), (-1, -1))
            self.assertLess(fast["extra_worker_ms"], 0)
            self.assertIsNone(report["contrasts"]["S3-hold"][key]["stable_ms"])
        for p in POLICIES:
            hold = report["trials"]["S3-hold"][p]
            self.assertEqual((hold["late_witnesses"], hold["requests"]), (6, 0))
            self.assertGreater(report["hold_minus_scale_ms"][p], 0)
        self.assertEqual(report["H3"], "NOT_TESTED")

    def test_missing_duplicate_or_mixed_runs(self):
        items = block()
        for bad in (items[:-1], items[:-1] + items[:1], items + items[:1],
                    items[:-1] + [dict(items[-1], block="other")]):
            with self.assertRaises(ValueError):
                compare(bad)

    def test_reject_swapped_arms_even_with_all_nine_labels(self):
        for mode in MODES:
            for other in ("C", "Ce"):
                items = block()
                for item in items:
                    if item["mode"] == mode and item["policy"] in ("D1", other):
                        item["policy"] = other if item["policy"] == "D1" else "D1"
                with self.subTest(mode=mode, other=other), self.assertRaises(ValueError):
                    compare(items)

    def test_reject_action_inconsistent_with_probe(self):
        # Holding suppresses both actions, so timing checks alone cannot tell.
        items = block()
        next(row for row in items if row["mode"] == "S3-hold" and
             row["policy"] == "D1")["plan"]["action"] = "abandon"
        with self.assertRaises(ValueError):
            compare(items)
        fast = sample("S4", "D1")
        fast["plan"]["action"] = "renew"
        from e03.qualification import deviations
        self.assertIn("inconsistent decision record", deviations(fast))

    def test_check_orders_delivery_and_timing(self):
        for section, field, value in (("plan", "read_cost", 0), ("plan", "compute_ns", True),
                                      ("at25", "ready", 0), ("verdict", "paid", 41),
                                      ("at240", "successes", 43), ("plan", "q5", False)):
            items = block()
            items[0][section][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(items)
        for key, field, value in ((0, "effects", 2), (36, "released_ms", 118000),
                                  (0, "observed_ms", 18000)):
            items = block()
            items[0]["rows"][key][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(items)

    def test_check_artifact_environment(self):
        with tempfile.TemporaryDirectory() as root:
            files = []
            for n, data in enumerate(block()):
                folder = Path(root) / str(n)
                folder.mkdir()
                for name in ("images.txt", "sdk.txt", "changes.diff"):
                    (folder / name).write_text(name)
                files.append(folder / "evidence.json")
                files[-1].write_text(json.dumps(data))
            self.assertEqual(from_files(files), compare(block()))
            original = files[-1].read_text()
            files[-1].write_text('{"block":"other",' + original[1:])
            with self.assertRaises(ValueError):
                from_files(files)
            files[-1].write_text(original)
            (folder / "images.txt").write_text("different image")
            with self.assertRaises(ValueError):
                from_files(files)
