import copy
import json
import unittest

import check_bicep as verifier


class DeploymentParity(unittest.TestCase):
    def setUp(self):
        self.ref = json.loads((verifier.HERE / "azure.catalog.arm.json").read_text())
        self.model = copy.deepcopy(self.ref)

    def test_child_name_and_order(self):
        name = "[format('{0}/{1}', parameters('modelName'), 'aarm-catalog-journey')]"
        self.model["resources"][0]["name"] = name
        self.model["resources"].reverse()
        verifier.compare(self.model, self.ref)

    def test_impact(self):
        self.model["resources"][0]["properties"]["impact"] = "Standard"
        self.assertRaises(ValueError, verifier.compare, self.model, self.ref)

    def test_missing_dependency(self):
        self.model["resources"][-1]["dependsOn"].pop()
        self.assertRaises(ValueError, verifier.compare, self.model, self.ref)

    def test_extra_resource(self):
        self.model["resources"].append(self.model["resources"][0])
        self.assertRaises(ValueError, verifier.compare, self.model, self.ref)
