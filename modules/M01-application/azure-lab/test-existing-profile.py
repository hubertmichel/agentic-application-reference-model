#!/usr/bin/env python3
import importlib.util
import pathlib
import unittest

spec = importlib.util.spec_from_file_location("check", pathlib.Path(__file__).with_name("check-existing-profile.py"))
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

def inventory(*types):
    return {"templates": [{"resources": [{"type": t} for t in types]}]}

class ExistingTests(unittest.TestCase):
    def test_existing(self):
        self.assertFalse(check.validate_existing(inventory("Microsoft.App/containerApps"))["subscription_wrapper_present"])
    def test_subscription_wrapper_reported(self):
        self.assertTrue(check.validate_existing(inventory("Microsoft.App/containerApps", "Microsoft.Resources/resourceGroups"))["subscription_wrapper_present"])
    def test_forbidden(self):
        for t in sorted(check.FOUNDATIONS | {"microsoft.authorization/roleassignments", "unresolved resource type"}):
            with self.subTest(t=t), self.assertRaises(ValueError):
                check.validate_existing(inventory("Microsoft.App/containerApps", t))
    def test_empty(self):
        with self.assertRaises(ValueError):
            check.validate_existing(inventory())
    def test_subscription_bootstrap_rejected(self):
        with self.assertRaises(ValueError):
            check.validate_bootstrap({"$schema": "https://schema.management.azure.com/schemas/2018-05-01/subscriptionDeploymentTemplate.json#"})

if __name__ == "__main__":
    unittest.main()
