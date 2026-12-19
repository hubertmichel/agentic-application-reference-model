"""M04.1: evidence-bound diagnostic hypotheses, offline and fail-closed."""
import argparse
import hashlib
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = {"payment-processor", "order-processor", "eventbus", "ordering-api", "postgres", "identity-api"}
SCHEMA = "aarm.diagnostic-evidence.v1"
FIELDS = {"schema", "incidentSha256", "environment", "trial", "alertMode", "source",
          "collectedAt", "ruleDefinition", "alertInstance", "logAnalytics", "metric",
          "aggregation", "granularity", "windowStart", "windowEnd", "memory"}
ROW_FIELDS = {"component", "count", "first", "last", "minPct", "maxPct"}


def utc(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?Z", value):
        raise ValueError("UTC required")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                     allow_nan=False).encode("utf-8")).hexdigest()


def percentage(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 100


def diagnose(incident, evidence):
    """Inputs must be vetted by an operator; hashes bind supplied data, not its authenticity."""
    if (incident.get("schema") != "aarm.incident.v1" or incident.get("allowedActions") != []
            or incident.get("decision") != "human_review"
            or "rootCause" not in incident or incident["rootCause"] is not None
            or "customerImpact" not in incident or incident["customerImpact"] is not None):
        raise ValueError("unsupported incident")
    a = incident["alert"]
    if (a["environment"] != "lab01" or a["journey"] != "payment" or a["objective"] != "completion"
            or a["mode"] not in {"SIMULATION", "LIVE"}
            or a["rule"] != "aarm-m03-burn-fast-lab01"
            or {c["component"] for c in incident["components"]} != SCOPE):
        raise ValueError("unsupported scope")
    if set(evidence) != FIELDS or evidence["schema"] != SCHEMA:
        raise ValueError("unexpected evidence schema")
    if (evidence["incidentSha256"] != digest(incident) or evidence["environment"] != a["environment"]
            or evidence["trial"] != a["trial"] or evidence["alertMode"] != a["mode"]):
        raise ValueError("evidence binding mismatch")
    if (evidence["source"] != "SRE_AGENT_REPORTED_SUMMARY"
            or evidence["ruleDefinition"] not in {"REPORTED_READ", "UNKNOWN"}
            or evidence["alertInstance"] != "NOT_VERIFIED_BY_AGENT"
            or evidence["logAnalytics"] not in {"ACCESS_DENIED", "NOT_QUERIED"}
            or (evidence["metric"], evidence["aggregation"], evidence["granularity"]) !=
               ("MemoryPercentage", "Average", "PT1M")):
        raise ValueError("unsupported evidence provenance or measurement")
    fired, collected = utc(a["fired"]), utc(evidence["collectedAt"])
    start, end = utc(evidence["windowStart"]), utc(evidence["windowEnd"])
    if (start != fired - timedelta(minutes=5) or end != fired or collected < end
            or fired.second != 0
            or (a["resolved"] is not None and not fired <= utc(a["resolved"]) <= collected)):
        raise ValueError("invalid incident window or chronology")
    results = {}
    if not isinstance(evidence["memory"], list):
        raise ValueError("memory summary list required")
    for row in evidence["memory"]:
        if set(row) != ROW_FIELDS:
            raise ValueError("unexpected summary fields")
        key = row["component"]
        if key not in SCOPE or key in results:
            raise ValueError("out-of-scope or duplicate component")
        first, last = utc(row["first"]), utc(row["last"])
        count, low, high = row["count"], row["minPct"], row["maxPct"]
        if (type(count) is not int or not 1 <= count <= 5 or not start <= first <= last < end
                or first.second or last.second or count > (last-first).total_seconds()/60+1
                or (count == 1 and (first != last or low != high))
                or (count > 1 and first == last)
                or not percentage(low) or not percentage(high) or low > high):
            raise ValueError("invalid memory summary")
        results[key] = row
    hypotheses = []
    for key in ["payment-processor", "order-processor"]:
        row = results.get(key)
        if row is None:
            status = "INSUFFICIENT_EVIDENCE"
        elif row["maxPct"] >= 80:
            status = "COINCIDENT_PRESSURE_ONLY"
        elif row["count"] == 5:
            status = "DISFAVORED_BY_REPORTED_MEMORY"
        else:
            status = "INSUFFICIENT_EVIDENCE"
        hypotheses.append({"id": "MEMORY_" + key, "component": key, "status": status,
                           "nextCheck": "VERIFY_INDEPENDENT_MEMORY_AND_PROCESSING_LATENCY"})
    hypotheses += [
        {"id": "EVENT_DELIVERY_DELAY", "component": "eventbus", "status": "INSUFFICIENT_EVIDENCE",
         "nextCheck": "CORRELATE_EVENT_PUBLICATION_AND_CONSUMPTION"},
        {"id": "PERSISTENCE_DELAY", "component": "postgres", "status": "INSUFFICIENT_EVIDENCE",
         "nextCheck": "CORRELATE_DATABASE_LATENCY_AND_ORDER_STATUS"}]
    return {
        "schema": "aarm.diagnosis.v1", "incidentSha256": digest(incident),
        "evidenceSha256": digest(evidence), "environment": "lab01", "trial": a["trial"],
        "alertMode": a["mode"], "classification": "EXERCISE" if a["mode"] == "SIMULATION" else "UNVERIFIED_LIVE",
        "evidenceQuality": "AGENT_REPORTED_NOT_INDEPENDENTLY_ATTESTED",
        "chronology": {"fired": a["fired"], "resolved": a["resolved"],
                       "source": "M03_INCIDENT_PACKET", "instanceVerifiedByAgent": False},
        "ruleDefinition": evidence["ruleDefinition"], "logAnalytics": evidence["logAnalytics"],
        "memoryCoverage": {"reportedComponents": len(results), "expectedComponents": len(SCOPE),
                           "fullWindowComponents": sum(row["count"] == 5 for row in results.values()),
                           "reportedPoints": sum(r["count"] for r in results.values())},
        "memorySummaries": [results[key] for key in sorted(results)],
        "hypotheses": hypotheses, "rootCause": None, "customerImpact": None,
        "decision": "CLASSIFY_EXERCISE" if a["mode"] == "SIMULATION" else "HOLD_FOR_MORE_EVIDENCE",
        "requiresHumanReview": True, "executionAuthorized": False, "allowedActions": [],
    }


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--incident", type=Path, default=HERE.parent / "M03-awareness" / "incident.payment.json")
    parser.add_argument("--evidence", type=Path, default=HERE / "evidence.payment.json")
    args = parser.parse_args()
    print(json.dumps(diagnose(read(args.incident), read(args.evidence)), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
