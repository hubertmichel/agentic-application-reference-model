"""Read-only link to the M03/M04 payment exercise. No inputs for policy or judge."""
import hashlib
import json
from pathlib import Path


M03 = "modules/M03-awareness/"
M04 = "modules/M04-diagnosis/"
INCIDENT = M03 + "incident.payment.json"
DECISION = M03 + "decision.payment.json"
SLO = M03 + "slo.policy.json"
DIAGNOSIS = M04 + "diagnosis.payment.json"
ACCEPTANCE = M04 + "acceptance.payment.json"
BASELINE = "d2e7029ea8dbbd3f43e27e7de58c1467ebbd960c"
# These anchors also bind the incident and diagnosis via the modules' own hashes.
# They identify a reviewed baseline, not a signature or evidence of live service.
ANCHORS = {
    DECISION: "d937da5873d95e8dbd9148647023672b67db6c3c8fa34fe9c30fef1770f03016",
    SLO: "ac723aa74b17c367cc92ab48fc0779a3031a3af5a5af3668f2b016707bd6f9dd",
    ACCEPTANCE: "f1bc489e92835277742f4c452396cc7f7d1bfe8b78b888e707125ca23422030d",
}


def _unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("ambiguous M03/M04 source: duplicate JSON key")
    return result


def _digest(obj):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                     separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def load_context(root: Path) -> dict:
    """Fail closed on record drift. Never import an approval or a live signal."""
    data = {}
    for name in (*ANCHORS, INCIDENT, DIAGNOSIS):
        path = root / name
        if not path.is_file() or path.is_symlink() or path.resolve() != root.resolve() / name:
            raise ValueError(f"missing or redirected M03/M04 record: {name}")
        data[name] = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    hashes = {name: _digest(record) for name, record in data.items()}
    for name, expected in ANCHORS.items():
        if hashes[name] != expected:
            raise ValueError(f"unexpected M03/M04 baseline: {name}")
    decision, acceptance = data[DECISION], data[ACCEPTANCE]
    if hashes[INCIDENT] != decision["evidenceSha256"]:
        raise ValueError("M03 proposal does not match the incident")
    if hashes[DIAGNOSIS] != acceptance["outputSha256"]["diagnosis.payment.json"]:
        raise ValueError("M04 acceptance does not match the diagnosis")

    incident, diagnosis, policy = data[INCIDENT], data[DIAGNOSIS], data[SLO]
    if (diagnosis["incidentSha256"] != hashes[INCIDENT]
            or incident["target"] != policy["journeys"]["payment"]
            or incident["policy"] != policy["version"]
            or incident["alert"]["mode"] != "SIMULATION"
            or diagnosis["classification"] != "EXERCISE"
            or acceptance["pedagogicalAcceptance"] != "PASS_WITH_LIMITATIONS"
            or acceptance["handoff"]["decision"] != "DEFAULT_DENY"
            or acceptance["productionReady"] is not False):
        raise ValueError("inconsistent M03/M04 exercise scope")
    for record in (decision, diagnosis, acceptance, acceptance["handoff"]):
        if record["executionAuthorized"] is not False or record["allowedActions"] != []:
            raise ValueError("M03/M04 cannot authorize an intervention")
    return {
        "scope": "HISTORICAL_SIMULATION_CONTEXT_ONLY",
        "sourceCommit": BASELINE,
        "sourceSha256": hashes,
        "historicalTrial": incident["alert"]["trial"],
        "journey": incident["alert"]["journey"],
        "eshopRevision": incident["revision"],
        "secondarySloReferenceOnly": incident["target"],
        "diagnosisAcceptance": acceptance["pedagogicalAcceptance"],
        "rootCause": diagnosis["rootCause"],
        "customerImpact": diagnosis["customerImpact"],
        "executionAuthorized": False,
        "allowedActions": [],
    }
