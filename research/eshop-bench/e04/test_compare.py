"""Synthetic trials exercise the comparison, never the reported measurements."""
import json
from pathlib import Path
import tempfile
import unittest

from compare import compare, from_files, MODES, POLICIES, FRESHNESS
from distributed.instrument import PIN
from distributed.verdict import assess
from plant import schedule


def sample(mode, freshness, policy):
    clear = mode == "S4"
    stale = {"Fresh": (), "Q1": ("q1",), "Q2": ("q2",), "Both": ("q1", "q2")}[freshness]
    issued = {q: -21000 if q in stale else 0 for q in ("q1", "q2")}
    reads = list(stale)
    if freshness == "Fresh" and policy == "D1":
        reads = ["q2"]
    if freshness == "Both" and policy != "C":
        reads.reverse()
    if clear:
        reads = reads[:1]
    first_cost = sum(3 if q == "q1" else 2 for q in reads)
    apply = not (clear and reads)
    decision = 25004 + len(reads) * 1000
    five = decision + 12400 if apply else None
    q = dict(consumers=3, ready=0 if clear else 30, paid=36 if clear else 3,
             successes=36 if clear else 3)
    plan = dict(first=reads[0] if reads else "renew", reads=reads, first_cost=first_cost,
                old_scope_blocked=True, action="renew" if apply else "abandon",
                decision_ms=decision, compute_ns=1000, read_cost=first_cost + 2 * apply, q5=apply,
                q5_ms=decision + 11000 if apply else None)
    rows = [dict(id=o.key, released_ms=o.release, observed_ms=o.finish, verified_ms=o.finish,
                 cents=19999, samples=1, status="Paid", transitions=1, effects=1,
                 notifications=1, outbox=1, regressions=0) for o in schedule(clear, five)]
    return dict(block="test-1", policy=policy, mode=mode, schema="aarm.research.e04.v1",
                clock="monotonic_ms", upstream=PIN, negative_control="43_StockConfirmed",
                freshness=freshness, issued_ms=issued, audit_sample_ms=500 if clear else 16020,
                audit27=dict(ms=27000, sample_ms=500 if clear else 16020, **q),
                revision_change_ms=8000, notice_ms=9000, plan=plan, deviations=[],
                at25=dict(ms=25000, **q), at26=dict(ms=26000, **q),
                request_ms=decision if apply else None, response_ms=decision + 10000 if apply else None,
                five_consumers_ms=five, last_initial_paid_ms=max(r["observed_ms"] for r in rows[:36]),
                at240=dict(consumers=5 if apply else 3, ms=240004, ready=0, paid=42, successes=42),
                rows=rows, verdict=assess(rows))


def block():
    return [sample(m, f, p) for m in MODES for f in FRESHNESS for p in POLICIES]


class ComparisonTests(unittest.TestCase):
    def test_signed_contrasts(self):
        report = compare(reversed(block()))
        contrasts = report["contrasts"]
        for key in ("D1-C", "D1-Ce"):
            slow = contrasts["S3"]["Fresh"][key]
            self.assertEqual((slow["decision_ms"], slow["read_cost"]), (1000, 2))
            fast = contrasts["S4"]["Fresh"][key]
            self.assertEqual((fast["avoidable_requests"], fast["avoidable_scale_outs"]), (-1, -1))
            self.assertLess(fast["extra_worker_ms"], 0)
        self.assertEqual(contrasts["S4"]["Both"]["Ce-C"]["first_cost"], -1)
        self.assertEqual(contrasts["S4"]["Both"]["D1-Ce"]["first_cost"], 0)
        slow = report["trials"]["S3"]["Both"]
        self.assertEqual(slow["C"]["reads"], ["q1", "q2"])
        self.assertEqual(slow["Ce"]["reads"], ["q2", "q1"])
        for arm in slow.values():
            self.assertEqual((arm["read_count"], arm["first_cost"], arm["read_cost"]), (2, 5, 7))
        self.assertEqual(report["H3"], "NOT_TESTED")

    def test_preserve_negative_business_outcome(self):
        items = block()
        target = items[0]
        target["rows"][-1].update(observed_ms=212000, verified_ms=212000)
        target["verdict"] = assess(target["rows"])
        report = compare(items)
        row = report["trials"]["S3"]["Fresh"]["D1"]
        self.assertFalse(row["recovered"])
        self.assertEqual(row["late_witnesses"], 1)
        self.assertIsNone(report["contrasts"]["S3"]["Fresh"]["D1-C"]["stable_ms"])

    def test_missing_duplicate_or_mixed_runs(self):
        items = block()
        for bad in (items[:-1], items[:-1] + items[:1], items + items[:1],
                    items[:-1] + [dict(items[-1], block="other")]):
            with self.assertRaises(ValueError):
                compare(bad)

    def test_reject_swapped_freshness_or_policy(self):
        for field, a, b in (("freshness", 0, 3), ("policy", 10, 11)):
            items = block()
            items[a][field], items[b][field] = items[b][field], items[a][field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(items)

    def test_check_orders_delivery_and_timing(self):
        for section, field, value in (("plan", "first_cost", 3), ("plan", "read_cost", 0),
                                      ("issued_ms", "q2", -21000), ("audit27", "paid", 2), ("plan", "compute_ns", True),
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

    def test_reject_wrong_version(self):
        items = block()
        items[0]["upstream"] = "other"
        with self.assertRaises(ValueError):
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
