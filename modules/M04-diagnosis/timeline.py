"""M04.2: reconstruct a bounded, pseudonymized span timeline without executing Azure calls."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = {"payment-processor", "order-processor", "eventbus", "ordering-api", "postgres", "identity-api"}
PHASES = {"REQUEST", "SEND", "PROCESS", "DB_CALL", "READ_STATUS"}
RESERVED_HISTORICAL_TRIALS = {"m0312-fast-offset"}
FIELDS = {"schema", "environment", "trial", "source", "diagnosisSha256", "windowStart", "windowEnd",
          "transactionAlias", "spans"}
SPAN_FIELDS = {"trace", "span", "parent", "links", "component", "phase", "start", "end"}


def utc(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?Z", value):
        raise ValueError("UTC timestamps with seconds, optional milliseconds required")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                     allow_nan=False).encode("utf-8")).hexdigest()


def alias(value, prefix):
    return isinstance(value, str) and re.fullmatch(prefix + r"\d{2,4}", value) is not None


def ms(delta):
    return delta // timedelta(milliseconds=1)


def build(data, diagnosis):
    if not isinstance(data, dict) or set(data) != FIELDS or data["schema"] != "aarm.timeline-input.v1":
        raise ValueError("unsupported timeline schema")
    if data["environment"] != "lab01" or not isinstance(data["trial"], str) or not re.fullmatch(r"[a-z0-9-]{1,48}", data["trial"]):
        raise ValueError("invalid scope")
    start, end = utc(data["windowStart"]), utc(data["windowEnd"])
    if not timedelta(0) < end-start <= timedelta(minutes=5):
        raise ValueError("window must be strictly positive and at most five minutes")
    source = data["source"]
    historical = source == "HISTORICAL_NO_EXPORT"
    if source not in {"HISTORICAL_NO_EXPORT", "SYNTHETIC_FIXTURE", "OPERATOR_NORMALIZED_EXPORT"}:
        raise ValueError("unsupported provenance")
    if not isinstance(data["spans"], list) or len(data["spans"]) > 500:
        raise ValueError("bounded span list required")
    if historical:
        if (diagnosis["schema"] != "aarm.diagnosis.v1" or diagnosis["environment"] != "lab01"
                or diagnosis["alertMode"] != "SIMULATION" or diagnosis["trial"] != data["trial"]
                or data["diagnosisSha256"] != digest(diagnosis) or data["transactionAlias"] is not None
                or data["spans"]):
            raise ValueError("historical gap cannot contain spans or a transaction")
        fired_text = diagnosis["chronology"]["fired"]
        if isinstance(fired_text, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\dZ", fired_text):
            fired_text = fired_text[:-1] + ":00Z"
        fired = utc(fired_text)
        if start != fired - timedelta(minutes=5) or end != fired:
            raise ValueError("historical window mismatch")
    elif (data["diagnosisSha256"] is not None or data["trial"] == diagnosis["trial"]
          or data["trial"] in RESERVED_HISTORICAL_TRIALS
          or not alias(data["transactionAlias"], "x") or not data["spans"]):
        raise ValueError("independent capture must use its own trial and transaction alias")

    spans = {}
    for row in data["spans"]:
        if not isinstance(row, dict) or set(row) != SPAN_FIELDS:
            raise ValueError("unexpected span fields")
        key = (row["trace"], row["span"])
        if (not alias(key[0], "t") or not alias(key[1], "s") or key in spans
                or row["component"] not in SCOPE or row["phase"] not in PHASES):
            raise ValueError("invalid span identity, component or phase")
        a, b = utc(row["start"]), utc(row["end"])
        if not start <= a <= b <= end:
            raise ValueError("invalid span interval")
        if row["parent"] is not None and (not alias(row["parent"], "s") or row["parent"] == key[1]):
            raise ValueError("invalid parent alias")
        if not isinstance(row["links"], list) or len(row["links"]) > 50:
            raise ValueError("invalid link list")
        links = set()
        for link in row["links"]:
            if not isinstance(link, dict) or set(link) != {"trace", "span"}:
                raise ValueError("unexpected link fields")
            target = (link["trace"], link["span"])
            if not alias(target[0], "t") or not alias(target[1], "s") or target == key or target in links:
                raise ValueError("invalid or duplicate link")
            links.add(target)
        spans[key] = row

    # Parentage is trace-local. Missing targets stay unknown; cycles are rejected.
    for key in spans:
        seen, cursor = set(), key
        while cursor in spans:
            if cursor in seen:
                raise ValueError("parent cycle")
            seen.add(cursor)
            parent = spans[cursor]["parent"]
            if parent is None:
                break
            cursor = (cursor[0], parent)

    parents, links, gaps, rows = [], [], [], []
    missing_parents = missing_links = 0
    for key, row in sorted(spans.items(), key=lambda item: (utc(item[1]["start"]), item[0])):
        rows.append({"trace": key[0], "span": key[1], "component": row["component"], "phase": row["phase"],
                     "start": row["start"], "end": row["end"],
                     "durationMs": ms(utc(row["end"])-utc(row["start"]))})
        if row["parent"] is not None:
            parent = (key[0], row["parent"])
            present = parent in spans
            missing_parents += int(not present)
            parents.append({"from": list(parent), "to": list(key), "present": present})
        for link in sorted(row["links"], key=lambda x: (x["trace"], x["span"])):
            target = (link["trace"], link["span"])
            present = target in spans
            missing_links += int(not present)
            links.append({"from": list(target), "to": list(key), "present": present})
            if present and spans[target]["phase"] == "SEND" and row["phase"] == "PROCESS":
                gap = ms(utc(row["start"])-utc(spans[target]["end"]))
                gaps.append({"from": list(target), "to": list(key), "signedTimestampGapMs": gap,
                             "interpretation": "CLOCK_OR_OVERLAP_UNCERTAIN" if gap < 0 else
                                               "OBSERVED_TIMESTAMP_GAP_NOT_QUEUE_LATENCY"})
    return {
        "schema": "aarm.timeline.v1", "inputSha256": digest(data), "environment": "lab01",
        "trial": data["trial"], "source": source, "diagnosisSha256": data["diagnosisSha256"],
        "classification": {"HISTORICAL_NO_EXPORT": "NO_TRACE_EXPORT",
                           "SYNTHETIC_FIXTURE": "SYNTHETIC_ONLY",
                           "OPERATOR_NORMALIZED_EXPORT": "REPORTED_EXPORT_NOT_ATTESTED"}[source],
        "clockSynchronizationVerified": False, "transactionCorrelationVerified": False,
        "coverage": {"spans": len(rows), "traceAliases": len({k[0] for k in spans}),
                     "missingParentTargets": missing_parents, "missingLinkTargets": missing_links},
        "timeline": rows, "parentEdges": parents, "spanLinks": links, "sendProcessGaps": gaps,
        "criticalPath": None, "rootCause": None, "customerImpact": None,
        "decision": "NO_TRACE_BASED_CONCLUSION" if historical else "REVIEW_TIMELINE_ONLY",
        "executionAuthorized": False, "allowedActions": [],
    }


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("nonfinite JSON value")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=unique_pairs, parse_constant=reject_constant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, default=HERE / "timeline.historical.input.json")
    parser.add_argument("--diagnosis", type=Path, default=HERE / "diagnosis.payment.json")
    args = parser.parse_args()
    print(json.dumps(build(read(args.capture), read(args.diagnosis)), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
