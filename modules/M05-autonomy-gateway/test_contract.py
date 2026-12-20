import copy
import json
import tempfile
import unittest
from pathlib import Path
from contract import HERE, inspect, read


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.contract = read(HERE / "contract.synthetic.json")

    def denied(self, mutate):
        contract = copy.deepcopy(self.contract)
        mutate(contract)
        with self.assertRaises(ValueError):
            inspect(contract)

    def test_valid_draft_never_authorizes(self):
        result = inspect(self.contract)
        self.assertTrue(result["validDeclaration"])
        self.assertEqual(result["declaredGrantCount"], 1)
        self.assertEqual(result["decision"], "DENY")
        self.assertFalse(result["executionAuthorized"])
        self.assertEqual(result["allowedActions"], [])

    def test_empty_grants_valid_deny(self):
        self.contract["grants"] = []
        self.contract["limits"]["maxOperations"] = 0
        self.assertEqual(inspect(self.contract)["declaredGrantCount"], 0)
        self.assertFalse(inspect(self.contract)["executionAuthorized"])

    def test_reproducibility(self):
        self.assertEqual(inspect(self.contract), read(HERE / "inspection.synthetic.json"))

    def test_unknown_field(self):
        self.denied(lambda c: c.update(executionAuthorized=True))

    def test_missing_field(self):
        self.denied(lambda c: c.pop("limits"))

    def test_unknown_schema(self):
        self.denied(lambda c: c.update(schema="aarm.aacs.contract.v9"))

    def test_live_environment(self):
        self.denied(lambda c: c.update(environment="lab01"))

    def test_active_contract(self):
        self.denied(lambda c: c.update(status="ACTIVE"))

    def test_default_allow(self):
        self.denied(lambda c: c.update(defaultDecision="ALLOW"))

    def test_agent_self_approval(self):
        self.denied(lambda c: c.update(approvers=[c["principal"]]))

    def test_duplicate_approver(self):
        self.denied(lambda c: c["approvers"].append(c["approvers"][0]))

    def test_external_issuer(self):
        self.denied(lambda c: c["principal"].update(issuer="real-issuer"))

    def test_invalid_identity(self):
        self.denied(lambda c: c["principal"].update(subject="*"))

    def test_wildcard_resource(self):
        self.denied(lambda c: c["grants"][0].update(resource="synthetic-*"))

    def test_real_resource(self):
        self.denied(lambda c: c["grants"][0].update(resource="lab01-payment-processor"))

    def test_unknown_operation(self):
        self.denied(lambda c: c["grants"][0].update(operation="DELETE"))

    def test_duplicate_pair(self):
        self.denied(lambda c: c["grants"].append(c["grants"][0]))

    def test_no_approval(self):
        self.denied(lambda c: c["grants"][0].update(approval="OPTIONAL"))

    def test_missing_evidence(self):
        self.denied(lambda c: c["grants"][0]["evidence"].pop())

    def test_duplicate_evidence(self):
        self.denied(lambda c: c["grants"][0]["evidence"].append("HUMAN_APPROVAL"))

    def test_missing_verification(self):
        self.denied(lambda c: c["grants"][0].pop("verification"))

    def test_missing_rollback(self):
        self.denied(lambda c: c["grants"][0].update(rollback="NONE"))

    def test_boolean_limit(self):
        self.denied(lambda c: c["limits"].update(maxOperations=True))

    def test_limit_zero_with_grant(self):
        self.denied(lambda c: c["limits"].update(maxOperations=0))

    def test_negative_cost(self):
        self.denied(lambda c: c["limits"].update(maxEstimatedCostMinor=-1))

    def test_duration_excess(self):
        self.denied(lambda c: c["limits"].update(maxDurationSeconds=3601))

    def test_reversed_window(self):
        self.denied(lambda c: c["validity"].update(notAfter=c["validity"]["notBefore"]))

    def test_long_window(self):
        self.denied(lambda c: c["validity"].update(notAfter="2026-12-22T11:00:00Z"))

    def test_noncanonical_time(self):
        self.denied(lambda c: c["validity"].update(notAfter="2026-12-20T11:00:00+00:00"))

    def test_no_anti_replay(self):
        self.denied(lambda c: c.update(antiReplay="NONE"))

    def test_duplicate_json_and_nonfinite(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "malformed.json"
            for value in ('{"x":1,"x":2}', '{"x":NaN}'):
                p.write_text(value, encoding="utf-8")
                with self.assertRaises(ValueError):
                    read(p)


if __name__ == "__main__":
    unittest.main()
