import unittest
from incident import POLICY, build, read, replay


class Incident(unittest.TestCase):
    def setUp(self):
        self.data = read("incident.exercise.json")

    def test_evidence(self):
        result = build(replay())
        self.assertEqual(result, read("incident.payment.json"))
        self.assertEqual(result["coverage"], [0, 6])
        self.assertFalse(result["coincidentPressure"])
        self.assertEqual(result["alert"]["fired"], "2026-12-19T21:16Z")
        self.assertNotIn(["payment-processor", "ordering-api"], result["links"])

    def test_scope_and_time(self):
        result = build(self.data)
        self.assertEqual(result["coverage"], [2, 6])
        self.assertEqual(result["coincidentPressure"], ["eventbus"])
        self.assertEqual(result["excluded"], 2)
        self.assertIsNone(result["rootCause"])
        self.assertIsNone(result["customerImpact"])
        self.assertEqual(result["allowedActions"], [])

    def test_dimensions(self):
        for journey in POLICY["journeys"]:
            for objective in ("completion", "timely"):
                for speed, windows in (("fast", [5, 60]), ("slow", [30, 360])):
                    r = build(dict(replay(), journey=journey, objective=objective,
                                   rule=f"aarm-m03-burn-{speed}-lab01"))
                    self.assertEqual(r["windowsMinutes"], windows)
                    self.assertIn(r["target"]["priority"], ("P1", "P2"))

    def test_isolation(self):
        sample = self.data["samples"][0]
        for k, v in (("trial", "other"), ("environment", "other"), ("mode", "LIVE"),
                     ("at", "2026-12-19T12:01Z")):
            self.assertFalse(build(dict(self.data, samples=[dict(sample, **{k:v})]))["coincidentPressure"])

    def test_latest_and_boundaries(self):
        sample = self.data["samples"][0]
        for value, expected in [(79, "Healthy"), (80, "Degraded"), (90, "Unhealthy")]:
            row = dict(sample, at="2026-12-19T11:55Z", memoryPct=value)
            result = build(dict(self.data, samples=[row]))
            self.assertEqual(next(c for c in result["components"] if c["component"]=="eventbus")["state"], expected)
            self.assertEqual(build(dict(self.data, samples=[sample, row]))["coincidentPressure"], ["eventbus"])

    def test_reject(self):
        s = self.data["samples"][0]
        for patch in [dict(samples=[s, s]), dict(mode="unknown"),
                      dict(resolved="2026-12-19T10:00Z"), dict(environment="prod"),
                      dict(objective="other"), dict(extra="unexpected"), dict(fired="12:00")]+[
                      dict(samples=[dict(s, memoryPct=v)]) for v in (-1, 101, True, float("nan"))]:
            with self.assertRaises(ValueError):
                build(dict(self.data, **patch))
