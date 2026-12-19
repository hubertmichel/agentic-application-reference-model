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

def bootstrap_fixture():
    return {
        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
        "variables": {"location": "westeurope"},
        "resources": [
            {"type": "Microsoft.ContainerRegistry/registries", "location": "westeurope",
             "sku": {"name": "Basic"}, "properties": {"adminUserEnabled": False, "roleAssignmentMode": "LegacyRegistryPermissions"}},
            {"type": "Microsoft.ManagedIdentity/userAssignedIdentities", "location": "[variables('location')]"},
            {"type": "Microsoft.OperationalInsights/workspaces", "location": "westeurope",
             "properties": {"workspaceCapping": {"dailyQuotaGb": 1}, "sku": {"name": "PerGB2018"}, "retentionInDays": 30}},
            {"type": "Microsoft.App/managedEnvironments", "location": "westeurope",
             "properties": {"workloadProfiles": [{"name": "Consumption", "workloadProfileType": "Consumption"}]}},
        ],
    }

class BootstrapTests(unittest.TestCase):
    def test_valid(self):
        result = check.validate_bootstrap(bootstrap_fixture())
        self.assertEqual(set(result["resource_types"]), check.FOUNDATIONS)
        self.assertEqual(result["role_assignments"], 0)

    def test_symbolic_resource_dictionary(self):
        doc = bootstrap_fixture()
        doc["resources"] = {f"r{i}": r for i, r in enumerate(doc["resources"])}
        self.assertEqual(check.validate_bootstrap(doc)["region"], "westeurope")

    def test_scope_and_dynamic_resources(self):
        for key, value in (("scope", "other"), ("resources", []), ("copy", {}), ("condition", False)):
            with self.subTest(key=key):
                doc = bootstrap_fixture()
                doc["resources"][0][key] = value
                with self.assertRaises(ValueError):
                    check.validate_bootstrap(doc)

    def test_extra_or_substituted_resource(self):
        for replace in (False, True):
            with self.subTest(replace=replace):
                doc = bootstrap_fixture()
                bad = {"type": "Microsoft.Authorization/roleAssignments", "location": "westeurope"}
                if replace:
                    doc["resources"][1] = bad
                else:
                    doc["resources"].append(bad)
                with self.assertRaises(ValueError):
                    check.validate_bootstrap(doc)

    def test_region(self):
        for variant in ("eastus", "[parameters('location')]"):
            doc = bootstrap_fixture()
            doc["resources"][0]["location"] = variant
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                check.validate_bootstrap(doc)
        doc = bootstrap_fixture()
        doc["variables"]["location"] = "eastus"
        with self.assertRaises(ValueError):
            check.validate_bootstrap(doc)

    def test_registry_profile(self):
        for key, value in (("adminUserEnabled", True), ("roleAssignmentMode", "AbacRepositoryPermissions")):
            doc = bootstrap_fixture()
            doc["resources"][0]["properties"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                check.validate_bootstrap(doc)
        doc = bootstrap_fixture()
        doc["resources"][0]["sku"]["name"] = "Premium"
        with self.assertRaises(ValueError):
            check.validate_bootstrap(doc)

    def test_log_profile(self):
        for key, value in (("workspaceCapping", {"dailyQuotaGb": -1}), ("sku", {"name": "CapacityReservation"}), ("retentionInDays", 90)):
            doc = bootstrap_fixture()
            doc["resources"][2]["properties"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                check.validate_bootstrap(doc)

    def test_environment_profile(self):
        doc = bootstrap_fixture()
        doc["resources"][3]["properties"]["workloadProfiles"].append({"name": "D4", "workloadProfileType": "D4"})
        with self.assertRaises(ValueError):
            check.validate_bootstrap(doc)

if __name__ == "__main__":
    unittest.main()
