"""Synthetic trials exercise the comparison, never the reported measurements."""
import json
from pathlib import Path
import tempfile
import unittest

from compare import compare, from_files, MODES, POLICIES, TELEMETRY
from e06.decision import decide, observe
from distributed.instrument import PIN
from distributed.verdict import assess
from plant import schedule


def sample(mode, telemetry, policy):
    clear = mode == "S4"
    issued = dict(q1=-21000, q2=-21000)
    q = dict(consumers=3, ready=0 if clear else 30, paid=36 if clear else 3,
             successes=36 if clear else 3)
    audit = {str(t): dict(ms=t, sample_ms=500 if clear else 16020, **q)
             for t in range(26000, 30000, 1000)}
    z, plan = decide(policy, lambda name, t: observe(name, t, telemetry, audit))
    apply = plan["action"] == "renew"
    decision = z.now + 4
    five = decision + 12400 if apply else None
    plan.update(decision_ms=decision, compute_ns=1000, q5=apply,
                q5_ms=decision + 11000 if apply else None)
    if apply:
        plan["read_cost"] += 2
    rows = [dict(id=o.key, released_ms=o.release, observed_ms=o.finish, verified_ms=o.finish,
                 cents=19999, samples=1, status="Paid", transitions=1, effects=1,
                 notifications=1, outbox=1, regressions=0) for o in schedule(clear, five)]
    return dict(block="test-1", policy=policy, mode=mode, schema="aarm.research.e06.v1",
                clock="monotonic_ms", upstream=PIN, negative_control="43_StockConfirmed",
                telemetry=telemetry, issued_ms=issued, audit=audit,
                revision_change_ms=8000, notice_ms=9000, plan=plan, deviations=[],
                at25=dict(ms=25000, **q), at26=audit["26000"].copy(),
                request_ms=decision if apply else None, response_ms=decision + 10000 if apply else None,
                five_consumers_ms=five, last_initial_paid_ms=max(r["observed_ms"] for r in rows[:36]),
                at240=dict(consumers=5 if apply else 3, ms=240004, ready=0, paid=42, successes=42),
                rows=rows, verdict=assess(rows))


def block():
    return [sample(m, t, p) for m in MODES for t in TELEMETRY for p in POLICIES]


class ComparisonTests(unittest.TestCase):
    def test_signed_contrasts(self):
        report = compare(reversed(block()))
        self.assertEqual(report["H3"], "NOT_TESTED")
        self.assertFalse(report["customer_ui_measured"])
        for t, delay in (("Nominal", 0), ("Delayed", 2000), ("Lost", 3000), ("Conflict", 1000)):
            fast = report["contrasts"]["S4"][t]
            for key in ("D1-C", "Ce-C"):
                self.assertEqual(fast[key]["q2_requested"], 1)
                self.assertEqual(fast[key]["decision_ms"], delay)
                self.assertEqual(fast[key]["read_cost"], 2 if delay else -1)
            self.assertTrue(all(v == 0 for v in fast["D1-Ce"].values()))
            for arm in report["trials"]["S4"][t].values():
                self.assertEqual((arm["action"], arm["requests"], arm["transfers"]), ("abandon", 0, 0))

    def test_failures_are_charged_and_unrequested_probes_distinguished(self):
        report = compare(block())
        for t, outcome in (("Nominal", "ok"), ("Delayed", "stale"), ("Lost", "timeout"),
                           ("Conflict", "conflict")):
            slow, fast = (report["trials"][m][t] for m in MODES)
            self.assertEqual(fast["C"]["q2_outcome"], "not_requested")
            self.assertEqual((fast["C"]["reads"], fast["C"]["read_cost"]), (["q1"], 3))
            for p in POLICIES:
                arm = slow[p]
                self.assertEqual(arm["reads"], ["q1", "q2"] if p == "C" else ["q2", "q1"])
                self.assertEqual((arm["q2_outcome"], arm["first_cost"]), (outcome, 5))
                if p != "C":
                    self.assertEqual(fast[p]["q2_outcome"], outcome)
                    self.assertEqual(fast[p]["reads"], ["q2"] if t == "Nominal" else ["q2", "q1"])
                    self.assertEqual(fast[p]["read_cost"], 2 if t == "Nominal" else 5)
                if t == "Nominal":
                    self.assertEqual((arm["action"], arm["read_cost"], arm["scale_outs"]), ("renew", 7, 1))
                else:
                    self.assertEqual((arm["action"], arm["read_cost"], arm["transfers"]), ("transfer", 5, 1))
                    self.assertEqual((arm["requests"], arm["scale_outs"], arm["extra_worker_ms"]), (0, 0, 0))
                    self.assertFalse(arm["recovered"])
                    self.assertIsNone(arm["stable_ms"])
                    self.assertGreater(arm["late_witnesses"], 0)

    def test_q2_exposure_and_schedule_across_the_block(self):
        report = compare(block())
        outcomes = []
        for mode, group in report["trials"].items():
            for regime, arms in group.items():
                delay = {"Nominal": 1000, "Delayed": 2000, "Lost": 3000, "Conflict": 1000}[regime]
                for policy, arm in arms.items():
                    with self.subTest(mode=mode, regime=regime, policy=policy):
                        outcomes.append(arm["q2_outcome"])
                        self.assertEqual(arm["q2_requested"], int(mode == "S3" or policy != "C"))
                        total = 1000 if "q1" in arm["reads"] else 0
                        total += delay * arm["q2_requested"]
                        self.assertEqual(arm["decision_ms"], 25004 + total)
                        self.assertEqual(arm["first_cost"], 3 * int("q1" in arm["reads"])
                                         + 2 * arm["q2_requested"])
        self.assertCountEqual(outcomes, ["not_requested"] * 4
                               + ["ok", "stale", "timeout", "conflict"] * 5)

    def test_preserve_negative_business_outcome(self):
        items = block()
        target = items[0]
        target["rows"][-1].update(observed_ms=212000, verified_ms=212000)
        target["verdict"] = assess(target["rows"])
        report = compare(items)
        row = report["trials"]["S3"]["Nominal"]["D1"]
        self.assertFalse(row["recovered"])
        self.assertEqual(row["late_witnesses"], 1)
        self.assertIsNone(report["contrasts"]["S3"]["Nominal"]["D1-C"]["stable_ms"])

    def test_missing_duplicate_or_mixed_runs(self):
        items = block()
        for bad in (items[:-1], items[:-1] + items[:1], items + items[:1],
                    items[:-1] + [dict(items[-1], block="other")]):
            with self.assertRaises(ValueError):
                compare(bad)

    def test_reject_swapped_telemetry_or_policy(self):
        for field, a, b in (("telemetry", 0, 3), ("policy", 10, 11)):
            items = block()
            items[a][field], items[b][field] = items[b][field], items[a][field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(items)

    def test_check_orders_delivery_and_timing(self):
        changes = (
            ("plan", "first_cost", 3), ("plan", "read_cost", 0), ("issued_ms", "q2", 0),
            ("at26", "paid", 2), ("plan", "compute_ns", True), ("at25", "ready", 0),
            ("verdict", "paid", 41), ("verdict", "recovered", 1), ("at240", "successes", 43),
            ("plan", "q5", False), ("plan", "q2_outcome", "not_requested"),
        )
        for section, field, value in changes:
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

    def test_reject_tampered_injection_or_unused_audit(self):
        items = block()
        lost = next(i for i in items if i["mode"] == "S3" and i["telemetry"] == "Lost"
                    and i["policy"] == "D1")
        self.assertEqual(lost["plan"]["events"][0]["outcome"], "timeout")
        lost["plan"]["events"][0]["outcome"] = "ok"
        with self.assertRaises(ValueError):
            compare(items)
        items = block()
        items[0]["audit"]["29000"]["paid"] += 1
        with self.assertRaises(ValueError):
            compare(items)

    def test_reject_rewritten_reports_or_timestamps(self):
        for regime, key, wrong in (("Nominal", "value", 0), ("Delayed", "produced_ms", -21001),
                                   ("Conflict", "value", False)):
            items = block()
            item = next(i for i in items if i["mode"] == "S4" and i["telemetry"] == regime
                        and i["policy"] == "D1")
            event = item["plan"]["events"][0]
            self.assertEqual(event["query"], "q2")
            event["reports"][-1][key] = wrong
            with self.subTest(regime=regime), self.assertRaises(ValueError):
                compare(items)

    def test_reject_wrong_version(self):
        for key, value in (("upstream", "other"), ("schema", "aarm.research.e05.v1")):
            items = block()
            items[0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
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
            with self.assertRaises(ValueError):
                from_files(files[:-1])
            original = files[-1].read_text()
            files[-1].write_text('{"block":"other",' + original[1:])
            with self.assertRaises(ValueError):
                from_files(files)
            files[-1].write_text(original)
            (folder / "images.txt").write_text("different image")
            with self.assertRaises(ValueError):
                from_files(files)
            (folder / "images.txt").unlink()
            with self.assertRaises(ValueError):
                from_files(files)
