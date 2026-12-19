"""M04.3: double RCA for the historical payment exercise; offline, no executables."""
import argparse
import json
from pathlib import Path
from diagnosis import diagnose
from timeline import build as build_timeline, digest, read

HERE = Path(__file__).parent
M03 = HERE.parent / "M03-awareness"
TRIAL = "m0312-fast-offset"


def build(incident, evidence, capture, burn):
    """Derive both analyses from the normalized inputs, not editable conclusions."""
    diag = diagnose(incident, evidence)
    timeline = build_timeline(capture, diag)
    alert = incident["alert"]
    if (diag["alertMode"] != "SIMULATION" or diag["trial"] != TRIAL
            or timeline["classification"] != "NO_TRACE_EXPORT" or timeline["trial"] != TRIAL):
        raise ValueError("M04.3 only accepts the independent historical exercise packet")
    if (burn["environment"] != "lab01" or burn["source"] != "Azure portal observations, KQL simulation only"
            or burn["timeZone"] != "UTC"):
        raise ValueError("unexpected historical provenance")
    event = burn["alertExercise"]
    if (event["source"] != "Azure Monitor alert history, minute precision"
            or event["rule"] != alert["rule"] or event["journey"] != alert["journey"]
            or event["objective"] != alert["objective"]
            or type(event["severity"]) is not int or type(incident["severity"]) is not int
            or event["severity"] != incident["severity"]
            or type(event["rows"]) is not int or event["rows"] != 1
            or burn["date"] + "T" + event["fired"] != alert["fired"]
            or burn["date"] + "T" + event["resolved"] != alert["resolved"]
            or burn["viewsExercise"]["anchor"] == event["anchor"]):
        raise ValueError("second exercise does not match the incident")
    limits = burn["limits"]
    for field in ("orders", "simulatedRowsIngested", "externalNotifications"):
        if type(limits[field]) is not int or limits[field] != 0:
            raise ValueError("exercise limits not established")
    restored = burn["restored"]
    if restored["exercise"] is not False or sorted(restored["enabled"]) != ["fast", "slow"]:
        raise ValueError("reported restoration not established")

    findings = [
        {"id": "G01", "state": "OBSERVED_EVIDENCE_GAP", "evidence": "TIMELINE",
         "finding": "NO_INDEPENDENT_TRACE_EXPORT",
         "effect": "CANNOT_CORRELATE_PAYMENT_EVENT_CHAIN"},
        {"id": "G02", "state": "OBSERVED_EVIDENCE_LIMIT", "evidence": "DIAGNOSIS",
         "finding": "AGGREGATED_AGENT_REPORT_NOT_INDEPENDENTLY_ATTESTED",
         "effect": "CANNOT_CERTIFY_SOURCE_OR_CAUSALITY"},
        {"id": "G03", "state": "UNKNOWN", "evidence": "DIAGNOSIS",
         "finding": "NO_ESTABLISHED_CUSTOMER_IMPACT_OR_TECHNICAL_CAUSE",
         "effect": "CANNOT_JUSTIFY_SERVICE_CHANGE"},
        {"id": "G04", "state": "DELIBERATE_BOUNDARY", "evidence": "DIAGNOSIS",
         "finding": ("READ_ACCESS_DENIED_AND_RESPECTED" if diag["logAnalytics"] == "ACCESS_DENIED"
                     else "LOG_ACCESS_NOT_TESTED"),
         "effect": "NO_PRIVILEGE_ESCALATION"},
        {"id": "G05", "state": "NOT_MEASURED", "evidence": "INCIDENT",
         "finding": "REPEAT_HUMAN_INTERVENTION_NOT_QUANTIFIED",
         "effect": "CANNOT_ASSERT_AUTONOMY_GAIN"},
    ]
    backlog = [
        {"id": "I01", "addresses": ["G01", "G02"], "category": "OBSERVABILITY",
         "proposal": "COLLECT_BOUNDED_CORRELATED_TRACE_WITH_APPROVED_READ_SCOPE",
         "acceptance": ["ONE_ISOLATED_TRIAL_WITH_SOURCE_AND_UTC_WINDOW",
                        "EXPLICIT_PARENT_AND_MESSAGING_LINK_COVERAGE", "MISSING_SPANS_MARKED_UNKNOWN"],
         "verification": "INDEPENDENT_REVIEW_REQUIRED"},
        {"id": "I02", "addresses": ["G02", "G03"], "category": "DIAGNOSIS",
         "proposal": "TEST_REFUTABLE_HYPOTHESES_AND_SEPARATE_IMPACT_FROM_ALERT",
         "acceptance": ["INDEPENDENT_SLI_AND_EVENT_EVIDENCE",
                        "NO_UNSUPPORTED_CAUSAL_CLAIM", "SIMULATION_AND_LIVE_REMAIN_SEPARATE"],
         "verification": "INDEPENDENT_REVIEW_REQUIRED"},
        {"id": "I03", "addresses": ["G04", "G05"], "category": "GOVERNANCE",
         "proposal": "RECORD_DENIALS_AND_REPEATED_MANUAL_STEPS_WITHOUT_WIDENING_ACCESS",
         "acceptance": ["DENIED_READ_STOPS_WITHOUT_RETRY_OR_ELEVATION",
                        "REPEAT_INTERVENTION_BASELINE_RECORDED", "NO_EXECUTION_AUTHORIZATION"],
         "verification": "INDEPENDENT_REVIEW_REQUIRED"},
    ]
    return {
        "schema": "aarm.double-rca.v1", "environment": "lab01", "trial": TRIAL,
        "classification": "SIMULATION_EXERCISE_ONLY",
        "evidence": {"incidentSha256": digest(incident), "burnObservationSha256": digest(burn),
                     "diagnosisSha256": digest(diag), "timelineSha256": digest(timeline)},
        "technicalRca": {"status": "NO_REAL_INCIDENT_CAUSE_ESTABLISHED", "rootCause": None,
                         "customerImpact": None,
                         "exerciseTrigger": "KQL_SIMULATION_REPORTED_IN_M03_12",
                         "exerciseRestoration": "REPORTED_NOT_INDEPENDENTLY_ATTESTED",
                         "hypotheses": diag["hypotheses"],
                         "notEstablished": ["REAL_PAYMENT_FAILURE", "APPLIED_MITIGATION", "END_TO_END_TRACE"]},
        "systemicRca": {"status": "EVIDENCE_GAPS_NOT_CAUSAL_FAILURES", "rootCause": None,
                        "findings": findings,
                        "autonomyOutcome": "NOT_TESTED",
                        "repeatHumanIntervention": "NOT_MEASURED"},
        "improvementBacklog": backlog,
        "closure": {"exercise": "CLASSIFY_AND_PRESERVE", "technicalRca": "UNRESOLVED",
                    "systemicRca": "REVIEW_GAPS", "requiresHumanReview": True,
                    "additionalEvidenceRequired": True},
        "executionAuthorized": False, "allowedActions": [],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--incident", type=Path, default=M03 / "incident.payment.json")
    parser.add_argument("--evidence", type=Path, default=HERE / "evidence.payment.json")
    parser.add_argument("--capture", type=Path, default=HERE / "timeline.historical.input.json")
    parser.add_argument("--burn", type=Path, default=M03 / "burn.observed.json")
    args = parser.parse_args()
    print(json.dumps(build(read(args.incident), read(args.evidence), read(args.capture), read(args.burn)),
                     ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
