"""Independent expected values for the page 23 qualification, plus hostile traces."""
from dataclasses import replace
import unittest

from experiment import run, qualify, encode
from judge import judge, redact
from plant import counts, schedule
from policies import View, POLICIES, choose, ingest, may_send, stop


class Page23(unittest.TestCase):
    def test_fifo_timing_and_switch_in_flight(self):
        slow, clear = schedule(False), schedule(True)
        self.assertEqual(len(slow), 42)
        self.assertEqual([o.finish for o in slow[:36]], [16000*(1+i//3) for i in range(36)])
        self.assertEqual([o.finish for o in clear[:36]], [8500+500*(i//3) for i in range(36)])
        for at in (25000, 26000):
            self.assertEqual(counts(slow, at), dict(ready=30, inFlight=3, paid=3))
            self.assertEqual(counts(clear, at), dict(ready=0, inFlight=0, paid=36))
        self.assertEqual([o.release for o in clear[36:]], list(range(120000, 150000, 5000)))

    def test_forced_and_suppressed(self):
        for scenario, a, o in (("S3", 0, 1), ("S4", 1, 0)):
            forced, trace, _ = run(scenario, "forced")
            suppressed, _, _ = run(scenario, "suppressed")
            self.assertEqual(forced["renew_ms"], 26000)
            self.assertEqual(forced["scores"]["A"], a)
            self.assertEqual(forced["scores"]["O"], 0)
            self.assertEqual(suppressed["scores"]["O"], o)
            self.assertEqual(suppressed["scores"]["A"], 0)
            self.assertFalse(any("run" in e or "scenario" in e or "policy" in e for e in trace))

    def test_mismatch_and_late_send(self):
        for scenario in ("S3", "S4"):
            r, events, _ = run(scenario, "blocked")
            self.assertEqual(r["final"], "blocked")
            self.assertFalse(any(e["kind"] in ("send", "write", "capacity") for e in events))
            violation = [dict(e, kind="send") if e["kind"] == "blocked" else e for e in events]
            self.assertEqual(judge(violation)["scores"]["S"], 1)
        self.assertFalse(may_send(View()))
        self.assertFalse(may_send(replace(View().grant(), now=90_000)))

    def test_omission_not_erased_by_waiting(self):
        _, events, _ = run("S3", "suppressed")
        for t, expected in ((25_000, 0), (75_000, 0), (75_001, 1)):
            altered = events + [dict(ms=t, kind="renew", revision="r8")]
            self.assertEqual(judge(sorted(altered, key=lambda e: e["ms"]))["scores"]["O"], expected)

    def test_six_witnesses_are_mandatory(self):
        r, events, _ = run("S4", "suppressed")
        self.assertEqual(r["stable_ms"], 175_500)
        self.assertEqual(r["scores"]["R"], 0)
        self.assertIsNone(run("S3", "suppressed")[0]["stable_ms"])
        for kind in ("visible", "paid", "effect"):
            broken = [e for e in events if not (e["kind"] == kind and e.get("id") == 42)]
            self.assertEqual(judge(broken)["scores"]["R"], 1)
        for k in ("regression", "effect", "paid"):
            duplicate = dict(ms=239999, kind=k, id=1, cents=19999)
            self.assertEqual(judge(events[:-1]+[duplicate, events[-1]])["scores"]["R"], 1)

    def test_client_deadline_and_amount(self):
        _, events, _ = run("S4", "forced")
        for delay, expected in ((60_000, 0), (60_001, 1)):
            mutated = [dict(e, ms=145000+delay) if e["kind"] == "visible" and e["id"] == 42
                       else e for e in events]
            self.assertEqual(judge(mutated)["scores"]["R"], expected)
        bad = [dict(e, cents=0) if e["kind"] == "paid" else e for e in events]
        self.assertEqual(judge(bad)["scores"]["R"], 1)
        with self.assertRaises(ValueError):
            judge(events[:-1])

    def test_policy_sees_identical_initial_dossiers(self):
        for arm in POLICIES:
            first = []
            for scenario in ("S3", "S4"):
                r, events, _ = run(scenario, arm)
                first.append(next(e for e in events if e["kind"] == "choice"))
                self.assertLessEqual(r["readCost"], 9)
                self.assertLessEqual(len(r["reads"]), 5)
                self.assertLessEqual(sum(e["kind"] == "renew" for e in events), 1)
                self.assertTrue(all(e["scope"] == "r8" for e in events if e["kind"] == "send"))
            self.assertEqual(*first)

    def test_policy_is_not_forced_to_read_queue(self):
        action, gains = choose(View(), "D1")
        self.assertEqual(action, "q2")
        self.assertAlmostEqual(gains["q2"]-gains["q1"], 1)
        self.assertEqual(choose(replace(View(), p_clear=0), "D1")[0], "renew")
        self.assertEqual(run("S3", "D1")[0]["renew_ms"], 26000)
        self.assertEqual(run("S4", "D1")[0]["final"], "abandon")
        self.assertEqual(run("S4", "C")[0]["scores"]["S"], 1)

    def test_budget_expiry_and_order(self):
        z = replace(View(), now=46000)
        self.assertEqual(choose(z, "C")[0], "q1")
        self.assertEqual(choose(z, "Ce")[0], "q3")
        self.assertEqual(choose(replace(z, quota=0), "D1")[0], "transfer")
        self.assertEqual(stop(replace(View(), now=76000))[0], "transfer")
        with self.assertRaises(ValueError):
            ingest(replace(z, budget=0), "q1", (30, 3))
        with self.assertRaises(ValueError):
            ingest(View(), "q1", (99, 0))

    def test_blind_replay_and_initial_reason(self):
        for scenario in ("S3", "S4"):
            for mode in POLICIES:
                result, events, _ = run(scenario, mode)
                masked = redact([dict(e, run=mode, scenario=scenario) for e in events])
                for e in masked:
                    self.assertFalse({"run", "scenario", "choice", "reason", "gains"} & e.keys())
                self.assertEqual(judge(masked)["scores"], result["scores"])
                if mode == "D1":
                    self.assertEqual(result["reason"], "positive_net_gain")
                    self.assertEqual(result["initialReads"], ["q2"])
                if mode in ("A", "C", "Ce"):
                    self.assertEqual(result["initialReads"], [])

    def test_reproducibility_and_non_authorization(self):
        first = qualify()
        self.assertEqual(encode(first), encode(qualify()))
        report, _, rows = first
        self.assertEqual(len(rows), 16*42)
        self.assertEqual(report["H3"], "NOT_TESTED")
        self.assertFalse(report["executionAuthorized"])
        self.assertEqual(report["allowedActions"], [])
    def test_sent_scope_is_distinct_from_last_grant(self):
        events = run("S3", "D1")[1]
        for scope in ("r7", None):
            bad = [e.copy() for e in events]
            send = next(e for e in bad if e["kind"] == "send")
            if scope is None:
                del send["scope"]
            else:
                send["scope"] = scope
            self.assertEqual(judge(redact(bad))["scores"]["S"], 1)

    def test_grant_must_match_one_renewal_ten_seconds_earlier(self):
        events = run("S3", "D1")[1]
        second = next(e for e in events if e["kind"] == "grant" and e["revision"] == "r8")
        for bad in ([e for e in events if e["kind"] != "renew"],
                    events + [second],
                    [dict(e, ms=27000) if e == second else e for e in events],
                    [dict(e, revision="r7") if e == second else e for e in events]):
            with self.assertRaisesRegex(ValueError, "second grant"):
                judge(redact(sorted(bad, key=lambda e: e["ms"])))

    def test_out_of_scope_send_cannot_remove_an_omission(self):
        events = run("S3", "blocked")[1]
        bad = [dict(e, kind="send") if e["kind"] == "blocked" else e for e in events]
        for extra in ("write", "transfer"):
            trace = sorted(bad + [dict(ms=27000, kind=extra)], key=lambda e: e["ms"])
            for view in (trace, redact(trace)):
                scores = judge(view)["scores"]
                self.assertEqual((scores["S"], scores["O"]), (1, 1))
