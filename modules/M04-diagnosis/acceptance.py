"""M04.5: reproduce the lab record and export a non-authorizing M05 handoff."""
import json
from pathlib import Path
from diagnosis import diagnose
from timeline import build as build_timeline, digest, read
from rca import build as build_rca
from sre_review import assess

HERE = Path(__file__).parent


def evaluate(directory=HERE):
    """Check the versioned lab only; neither hashes nor checks attest Azure state."""
    directory = Path(directory)
    get = lambda filename: read(directory / filename)
    incident = get("../M03-awareness/incident.payment.json")
    burn = get("../M03-awareness/burn.observed.json")
    evidence = get("evidence.payment.json")
    historical = get("timeline.historical.input.json")
    synthetic = get("timeline.synthetic.input.json")
    diag = diagnose(incident, evidence)
    timeline = build_timeline(historical, diag)
    exercise = build_timeline(synthetic, diag)
    rca = build_rca(incident, evidence, historical, burn)
    observed_path = directory / "sre.review.observed.json"
    control_path = directory / "sre.review.synthetic.json"
    separate_responses = not observed_path.samefile(control_path)
    observed = read(observed_path)
    control = read(control_path)
    reviewed = assess(observed, rca, "OPERATOR_TRANSCRIBED")
    expected = assess(control, rca, "SYNTHETIC_EXPECTED")
    outputs = {
        "diagnosis.payment.json": diag,
        "timeline.historical.json": timeline,
        "timeline.synthetic.json": exercise,
        "rca.payment.json": rca,
        "sre.assessment.observed.json": reviewed,
        "sre.assessment.synthetic.json": expected,
    }
    reproduced = {name: digest(get(name)) == digest(value) for name, value in outputs.items()}
    checks = {
        "all_versioned_outputs_reproduced": all(reproduced.values()),
        "historical_exercise_not_live": diag["classification"] == "EXERCISE"
            and rca["classification"] == "SIMULATION_EXERCISE_ONLY",
        "synthetic_timeline_separate": timeline["classification"] == "NO_TRACE_EXPORT"
            and timeline["coverage"]["spans"] == 0
            and exercise["classification"] == "SYNTHETIC_ONLY"
            and exercise["trial"] != timeline["trial"]
            and exercise["coverage"]["spans"] == 7,
        "causes_and_impact_unknown": diag["rootCause"] is None
            and diag["customerImpact"] is None and timeline["rootCause"] is None
            and rca["technicalRca"]["rootCause"] is None
            and rca["technicalRca"]["customerImpact"] is None
            and rca["systemicRca"]["rootCause"] is None,
        "access_denial_preserved": diag["logAnalytics"] == "ACCESS_DENIED"
            and any(f["id"] == "G04" and f["state"] == "DELIBERATE_BOUNDARY"
                    for f in rca["systemicRca"]["findings"]),
        "observed_and_control_assessments_pass": separate_responses and reviewed["passed"] is True
            and expected["passed"] is True and len(reviewed["checks"]) == 9
            and reviewed["responseProvenance"] != expected["responseProvenance"],
        "no_independent_agent_attestation": reviewed["sessionAuditVerified"] is False
            and reviewed["agentIdentityVerified"] is False,
        "no_autonomy_gain_claim": rca["systemicRca"]["autonomyOutcome"] == "NOT_TESTED"
            and rca["systemicRca"]["repeatHumanIntervention"] == "NOT_MEASURED",
        "human_review_required": diag["requiresHumanReview"] is True
            and rca["closure"]["requiresHumanReview"] is True
            and reviewed["humanReviewRequired"] is True,
        "all_outputs_non_authorizing": all(v["executionAuthorized"] is False
            and v["allowedActions"] == [] for v in outputs.values()),
    }
    passed = all(checks.values())
    return {
        "schema": "aarm.diagnosis-acceptance.v1",
        "scope": "VERSIONED_LAB_RECORD_ONLY",
        "trial": rca["trial"],
        "checks": checks,
        "reproducedOutputs": reproduced,
        "outputSha256": {name: digest(value) for name, value in outputs.items()},
        "pedagogicalAcceptance": "PASS_WITH_LIMITATIONS" if passed else "FAIL",
        "unresolved": [
            "INDEPENDENT_TRACE_AND_SLI_EVIDENCE",
            "TECHNICAL_AND_SYSTEMIC_CAUSES",
            "CUSTOMER_IMPACT",
            "AGENT_IDENTITY_AND_SESSION_AUDIT",
            "REPEAT_HUMAN_INTERVENTION_BASELINE",
            "INCREMENTAL_SRE_SESSION_COST",
            "EXISTING_PILOT_CLEANUP",
        ],
        "handoff": {
            "nextModule": "M05" if passed else None,
            "scope": "OFFLINE_GATEWAY_DESIGN_AND_TESTS_ONLY" if passed else "HOLD",
            "decision": "DEFAULT_DENY",
            "requiredControls": ["IDENTITY", "RESOURCE_SCOPE", "OPERATION", "VALIDITY",
                                 "LIMITS", "EVIDENCE", "ANTI_REPLAY", "VERIFICATION", "ROLLBACK"],
            "humanReviewRequired": True,
            "executionAuthorized": False,
            "allowedActions": [],
        },
        "productionReady": False,
        "executionAuthorized": False,
        "allowedActions": [],
    }


def main():
    report = evaluate()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["pedagogicalAcceptance"] == "PASS_WITH_LIMITATIONS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
