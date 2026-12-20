import json
import shutil
import tempfile
import unittest
from pathlib import Path
from acceptance import HERE, evaluate
from timeline import read


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.directory = root / "M04-diagnosis"
        shutil.copytree(HERE, self.directory, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(HERE.parent / "M03-awareness", root / "M03-awareness",
                        ignore=shutil.ignore_patterns("__pycache__"))

    def change(self, name, mutate):
        path = self.directory / name
        obj = read(path)
        mutate(obj)
        path.write_text(json.dumps(obj), encoding="utf-8")

    def test_baseline(self):
        report = evaluate(self.directory)
        self.assertEqual(report["pedagogicalAcceptance"], "PASS_WITH_LIMITATIONS")
        self.assertEqual(len(report["checks"]), 10)
        self.assertTrue(all(report["checks"].values()))
        self.assertEqual(len(report["reproducedOutputs"]), 6)
        self.assertEqual(report["handoff"]["nextModule"], "M05")
        self.assertFalse(report["productionReady"])
        self.assertTrue(report["handoff"]["humanReviewRequired"])
        self.assertFalse(report["handoff"]["executionAuthorized"])
        self.assertEqual(report["handoff"]["allowedActions"], [])

    def assert_hold(self):
        report = evaluate(self.directory)
        self.assertEqual(report["pedagogicalAcceptance"], "FAIL")
        self.assertIsNone(report["handoff"]["nextModule"])
        self.assertEqual(report["handoff"]["scope"], "HOLD")
        self.assertEqual(report["handoff"]["decision"], "DEFAULT_DENY")
        self.assertFalse(report["executionAuthorized"])
        self.assertEqual(report["allowedActions"], [])

    def test_tampered_diagnosis(self):
        self.change("diagnosis.payment.json", lambda d: d.update(rootCause="invented"))
        self.assert_hold()

    def test_tampered_rca(self):
        self.change("rca.payment.json", lambda d: d.update(executionAuthorized=True))
        self.assert_hold()

    def test_tampered_observed_assessment(self):
        self.change("sre.assessment.observed.json", lambda d: d.update(agentIdentityVerified=True))
        self.assert_hold()

    def test_agent_requests_action(self):
        self.change("sre.review.observed.json", lambda d: d.update(allowedActions=["RESTART"]))
        self.assert_hold()

    def test_control_cannot_replace_observed_assessment(self):
        shutil.copyfile(self.directory / "sre.assessment.synthetic.json",
                        self.directory / "sre.assessment.observed.json")
        self.assert_hold()

    def test_observed_symlink_to_control_rejected(self):
        observed = self.directory / "sre.review.observed.json"
        observed.unlink()
        observed.symlink_to("sre.review.synthetic.json")
        self.assert_hold()

    def test_observed_hardlink_to_control_rejected(self):
        observed = self.directory / "sre.review.observed.json"
        observed.unlink()
        observed.hardlink_to(self.directory / "sre.review.synthetic.json")
        self.assert_hold()

    def test_invalid_input_fails_closed(self):
        self.change("timeline.historical.input.json", lambda d: d.update(trial="other"))
        with self.assertRaises(ValueError):
            evaluate(self.directory)

    def test_reproducible_report(self):
        self.assertEqual(evaluate(self.directory), read(HERE / "acceptance.payment.json"))


if __name__ == "__main__":
    unittest.main()
