"""Reproduce the constructed diagnostic dataset on protocol v1.0 p. 19."""
from pathlib import Path
import subprocess
import sys
import unittest

from paired import analyse


def triplet(i):
    return {"id": f"seed-{i}", **{a: dict.fromkeys("SRFOA", 0) for a in ("D1", "C", "Ce")}}


def illustration(ce_only):
    rows = [triplet(i) for i in range(5000)]
    for event, x in zip("SRFOA", (5, 100, 100, 25, 25)):
        for row in rows[:x]:
            row["D1"][event] = 1
        for arm, y in (("C", 400), ("Ce", ce_only)):
            for row in rows[x:x+(y if event == "A" else x)]:
                row[arm][event] = 1
    return rows


class PairedTests(unittest.TestCase):
    def test_ten_contrasts(self):
        report = analyse(illustration(325))
        self.assertEqual(report["pattern"], "ALL_INSIDE")
        self.assertTrue(report["descriptiveOnly"])
        self.assertFalse(report["executionAuthorized"])
        self.assertEqual(report["allowedActions"], [])
        self.assertEqual(len(report["contrasts"]), 10)
        for c in report["contrasts"]:
            self.assertEqual(sum(c["counts"].values()), 5000)
            if c["event"] == "A":
                if c["control"] == "Ce":
                    self.assertEqual(c["estimate"], 6)
                    self.assertAlmostEqual(c["lower"], 4.610941671377615, places=10)
                    self.assertAlmostEqual(c["upper"], 7.369764939835134, places=10)
                else:
                    self.assertEqual(c["estimate"], 7.5)
                    self.assertAlmostEqual(c["lower"], 6.003207993729285, places=10)
            else:
                points = {"S": 0.31, "R": 1.22, "F": 1.22, "O": 0.63}
                self.assertEqual(round(100 * c["upper"], 2), points[c["event"]])
                self.assertEqual(c["lower"], -c["upper"])

    def test_weaker_gain_against_one_control_changes_pattern(self):
        self.assertEqual(analyse(illustration(225))["pattern"], "INCONCLUSIVE")
        self.assertEqual(analyse(illustration(110))["pattern"], "OUTSIDE")

    def test_concordance_does_not_imply_safety(self):
        rows = [triplet(i) for i in range(100)]
        for row in rows:
            for arm in ("D1", "C", "Ce"):
                row[arm]["S"] = 1
        c = analyse(rows)["contrasts"][0]
        self.assertEqual(c["counts"]["11"], 100)
        self.assertEqual(c["d1Rate"], 1)
        self.assertAlmostEqual(c["upper"], 1 - 0.00125**0.01, places=12)
        self.assertEqual(c["position"], "OVERLAP")

    def test_every_event_only_for_candidate(self):
        rows = [triplet(i) for i in range(100)]
        for row in rows:
            row["D1"]["S"] = row["D1"]["A"] = 1
        report = analyse(rows)
        self.assertEqual(report["contrasts"][0]["upper"], 1)
        self.assertEqual(report["contrasts"][4]["lower"], -100)
        self.assertEqual(report["pattern"], "OUTSIDE")

    def test_incomplete_or_invalid_pairs_never_dropped(self):
        invalid = [[], {}, [triplet(0)] * 2, [{"id": "test"}], [dict(triplet(0), id=" ")]]
        for bad in (None, True, 1.0, -1, 2, "0"):
            row = triplet(0)
            row["D1"]["S"] = bad
            invalid.append([row])
        row = triplet(0)
        del row["Ce"]["O"]
        invalid.append([row])
        for rows in invalid:
            with self.assertRaises(ValueError):
                analyse(rows)

    def test_cli_rejects_duplicate_json_fields(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("paired.py"))],
            input='[{"id":"a","id":"b"}]', capture_output=True, text=True,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("duplicate JSON key", proc.stderr)
        self.assertEqual(proc.stdout, "")
