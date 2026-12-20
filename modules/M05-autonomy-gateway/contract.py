"""AACS v0.1 teaching profile: validate declarations, never authorize execution."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
PROFILE = "aarm.aacs.contract.v0.1"
ID = re.compile(r"[a-z][a-z0-9-]{0,62}", re.ASCII)
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", re.ASCII)
REQUIRED_EVIDENCE = {"INDEPENDENT_IDENTITY", "INDEPENDENT_DIAGNOSTIC_EVIDENCE",
                     "RESOURCE_STATE", "COST_ESTIMATE", "HUMAN_APPROVAL"}


def reject(message):
    raise ValueError(message)


def object_fields(value, fields, label):
    if not isinstance(value, dict) or set(value) != set(fields):
        reject(f"{label}: missing or unexpected fields")


def token(value, label):
    if not isinstance(value, str) or not ID.fullmatch(value):
        reject(f"{label}: invalid identifier")
    return value


def bounded_int(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        reject(f"{label}: invalid integer limit")


def instant(value):
    if not isinstance(value, str) or not UTC.fullmatch(value):
        reject("validity: canonical UTC seconds required")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def identity(value, label):
    object_fields(value, ["issuer", "subject"], label)
    return (token(value["issuer"], label), token(value["subject"], label))


def validate(contract):
    """Validate shape and teaching-profile invariants only. Raise on invalid input."""
    object_fields(contract, ["schema", "contractId", "revision", "status", "environment",
                             "defaultDecision", "principal", "approvers", "validity",
                             "limits", "grants", "antiReplay"], "contract")
    if (contract["schema"] != PROFILE or contract["status"] != "DRAFT_OFFLINE"
            or contract["environment"] != "synthetic-lab"
            or contract["defaultDecision"] != "DENY"):
        reject("only default-deny drafts in synthetic-lab are supported")
    token(contract["contractId"], "contractId")
    bounded_int(contract["revision"], 1, 2147483647, "revision")
    principal = identity(contract["principal"], "principal")
    approvers = contract["approvers"]
    if not isinstance(approvers, list) or not 1 <= len(approvers) <= 16:
        reject("approvers: bounded nonempty list required")
    approvals = [identity(a, "approver") for a in approvers]
    if principal in approvals or len(set(approvals)) != len(approvals):
        reject("approvers must be distinct from principal and each other")
    # The teaching issuer is deliberately fictitious: not an Entra trust configuration.
    if principal[0] != "synthetic-issuer" or any(a[0] != "synthetic-issuer" for a in approvals):
        reject("only synthetic identities supported")
    validity = contract["validity"]
    object_fields(validity, ["notBefore", "notAfter"], "validity")
    first, last = instant(validity["notBefore"]), instant(validity["notAfter"])
    if not timedelta(0) < last - first <= timedelta(hours=24):
        reject("validity: interval must be positive and at most 24 hours")
    limits = contract["limits"]
    object_fields(limits, ["maxOperations", "maxDurationSeconds", "currency",
                           "maxEstimatedCostMinor"], "limits")
    bounded_int(limits["maxOperations"], 0, 10, "maxOperations")
    bounded_int(limits["maxDurationSeconds"], 1, 3600, "maxDurationSeconds")
    bounded_int(limits["maxEstimatedCostMinor"], 0, 1000, "maxEstimatedCostMinor")
    if limits["currency"] != "EUR":
        reject("limits: only EUR minor units supported by teaching profile")
    if contract["antiReplay"] != "REQUIRE_SINGLE_USE_REQUEST_ID":
        reject("anti-replay requirement must be explicit")
    grants = contract["grants"]
    if not isinstance(grants, list) or len(grants) > 16:
        reject("grants: bounded list required")
    if grants and limits["maxOperations"] == 0:
        reject("nonempty grants require a positive operation limit")
    pairs = set()
    for grant in grants:
        object_fields(grant, ["resource", "operation", "approval", "evidence",
                              "verification", "rollback"], "grant")
        resource = token(grant["resource"], "resource")
        if not resource.startswith("synthetic-") or resource == "synthetic-":
            reject("only exact synthetic resource aliases supported")
        operation = grant["operation"]
        if operation != "RESTART_COMPONENT":
            reject("unsupported teaching operation")
        pair = (resource, operation)
        if pair in pairs:
            reject("duplicate resource-operation pair")
        pairs.add(pair)
        if grant["approval"] != "REQUIRED":
            reject("human approval required")
        evidence = grant["evidence"]
        if (not isinstance(evidence, list) or not all(isinstance(e, str) for e in evidence)
                or len(evidence) != len(REQUIRED_EVIDENCE) or set(evidence) != REQUIRED_EVIDENCE):
            reject("all independent evidence requirements must be present exactly once")
        if grant["verification"] != "VERIFY_COMPONENT_HEALTH_AND_SLI":
            reject("verification procedure required")
        if grant["rollback"] != "STOP_AND_ESCALATE_IF_HEALTH_WORSENS":
            reject("failure handling required; restart itself is not reversible")


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            reject("duplicate JSON key")
        result[key] = value
    return result


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda value: reject("nonfinite JSON value"))


def inspect(contract):
    validate(contract)
    canonical = json.dumps(contract, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return {
        "schema": "aarm.aacs.contract-inspection.v0.1",
        "contractId": contract["contractId"],
        "contractSha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "validDeclaration": True,
        "scope": "SYNTHETIC_OFFLINE_STRUCTURE_ONLY",
        "declaredGrantCount": len(contract["grants"]),
        "decision": "DENY",
        "reason": "DRAFT_NOT_RUNTIME_AUTHORIZATION",
        "executionAuthorized": False,
        "allowedActions": [],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, default=HERE / "contract.synthetic.json")
    args = parser.parse_args()
    try:
        report = inspect(read(args.contract))
    except (ValueError, OSError, UnicodeError) as exc:
        parser.exit(2, f"invalid AACS declaration: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
