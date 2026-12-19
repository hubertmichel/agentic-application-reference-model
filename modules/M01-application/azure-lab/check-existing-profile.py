#!/usr/bin/env python3
"""Offline admission checks; not an ARM what-if or an authorization test."""
import json
import sys
from pathlib import Path

ALLOWED = {"microsoft.app/containerapps", "microsoft.resources/deployments", "microsoft.resources/resourcegroups"}
FOUNDATIONS = {
    "microsoft.containerregistry/registries",
    "microsoft.managedidentity/userassignedidentities",
    "microsoft.operationalinsights/workspaces",
    "microsoft.app/managedenvironments",
}

def validate_existing(inventory):
    resources = [r for t in inventory["templates"] for r in t["resources"]]
    if not resources or not any(r["type"].lower() == "microsoft.app/containerapps" for r in resources):
        raise ValueError("No application resources")
    if any(r["type"].lower() not in ALLOWED for r in resources):
        raise ValueError("Unexpected resource (including any new foundation or RBAC assignment)")
    wrapper = any(r["type"].lower() == "microsoft.resources/resourcegroups" for r in resources)
    return {"status": "offline check only", "foundation_creates": 0, "role_assignments": 0,
            "subscription_wrapper_present": wrapper,
            "warning": "Never execute emitted subscription wrappers. Native Aspire deploy must use existing group with group creation disabled and group-scoped identity."}

def validate_bootstrap(template):
    if not template.get("$schema", "").endswith("/deploymentTemplate.json#"):
        raise ValueError("Expected group-scope ARM schema")
    resources = template["resources"]
    if isinstance(resources, dict):
        resources = list(resources.values())
    if len(resources) != 4 or {r["type"].lower() for r in resources} != FOUNDATIONS:
        raise ValueError("Unexpected foundation resource types")
    if any(any(k in r for k in ("scope", "resources", "copy", "condition")) for r in resources):
        raise ValueError("Unexpected resource scope, nesting or dynamic deployment")
    if any(r.get("location") != "westeurope" and not (r.get("location") == "[variables(\'location\')]" and template.get("variables", {}).get("location") == "westeurope") for r in resources):
        raise ValueError("Unexpected region")
    by_type = {r["type"].lower(): r for r in resources}
    acr = by_type["microsoft.containerregistry/registries"]
    if acr["sku"]["name"] != "Basic" or acr["properties"]["adminUserEnabled"] is not False or acr["properties"]["roleAssignmentMode"] != "LegacyRegistryPermissions":
        raise ValueError("Unexpected registry profile")
    log = by_type["microsoft.operationalinsights/workspaces"]["properties"]
    if log["workspaceCapping"]["dailyQuotaGb"] != 1 or log["sku"]["name"] != "PerGB2018" or log["retentionInDays"] != 30:
        raise ValueError("Unexpected log profile")
    env = by_type["microsoft.app/managedenvironments"]["properties"]
    if env["workloadProfiles"] != [{"name": "Consumption", "workloadProfileType": "Consumption"}]:
        raise ValueError("Unexpected environment profile")
    return {"status": "offline bootstrap check only", "resource_types": sorted(FOUNDATIONS),
            "role_assignments": 0, "region": "westeurope", "log_daily_quota_gb": 1,
            "warning": "Log cap may overshoot; not a hard budget. No actual deployment."}

if __name__ == "__main__":
    bootstrap = sys.argv[1] == "--bootstrap"
    args = sys.argv[2:] if bootstrap else sys.argv[1:]
    data = json.loads(Path(args[0]).read_text())
    result = validate_bootstrap(data) if bootstrap else validate_existing(data)
    Path(args[1]).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
