"""M03.15: deterministic, offline decision proposals. No tools or Azure calls."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
POLICY = "aarm.m03.15.review.v1"
RULES = {"aarm-m03-burn-fast-lab01", "aarm-m03-burn-slow-lab01"}
JOURNEYS = {"catalog", "identity", "basket", "order", "payment"}


def utc(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?Z", value):
        raise ValueError("UTC timestamp required")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                     allow_nan=False).encode("utf-8")).hexdigest()


def propose(packet, at):
    """Accept an operator-reviewed M03.13 packet, not raw agent text."""
    now = utc(at)
    if (packet.get("schema") != "aarm.incident.v1" or packet.get("decision") != "human_review"
            or packet.get("allowedActions") != [] or "rootCause" not in packet
            or "customerImpact" not in packet or packet["rootCause"] is not None
            or packet["customerImpact"] is not None):
        raise ValueError("unsupported incident packet")
    alert = packet["alert"]
    if set(alert) != {"environment", "mode", "trial", "journey", "objective", "rule", "fired", "resolved"}:
        raise ValueError("unexpected alert fields")
    if (alert["environment"] != "lab01" or alert["mode"] not in {"SIMULATION", "LIVE"}
            or alert["journey"] not in JOURNEYS or alert["rule"] not in RULES
            or alert["objective"] not in {"completion", "timely"}
            or not isinstance(alert["trial"], str) or not re.fullmatch(r"[a-z0-9-]{1,48}", alert["trial"])):
        raise ValueError("scope or classification")
    fired = utc(alert["fired"])
    if fired > now or (alert["resolved"] is not None and not fired <= utc(alert["resolved"]) <= now):
        raise ValueError("invalid timeline")
    simulation = alert["mode"] == "SIMULATION"
    return {
        "schema": "aarm.decision.v1",
        "policy": POLICY,
        "evidenceSha256": digest(packet),
        "environment": "lab01",
        "mode": alert["mode"],
        "trial": alert["trial"],
        "journey": alert["journey"],
        "issuedAt": at,
        "expiresAt": (now + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "recommendation": "CLASSIFY_EXERCISE" if simulation else "HOLD_FOR_MORE_EVIDENCE",
        "reasonCodes": (["SIMULATION_NOT_CUSTOMER_INCIDENT"] if simulation else ["LIVE_LABEL_NOT_PROOF_OF_IMPACT"])
                       + ["ROOT_CAUSE_UNKNOWN", "CUSTOMER_IMPACT_UNKNOWN"],
        "readOnlyChecks": ["VERIFY_ALERT_INSTANCE", "VERIFY_JOURNEY_SLI", "VERIFY_CORRELATED_TELEMETRY"],
        "preconditions": ["VERIFY_SCOPE", "VERIFY_SOURCE_AND_TIMESTAMPS", "OPERATOR_REVIEW"],
        "blocked": ["REPLAY_PAYMENT", "RESTART", "SCALE", "CHANGE_RBAC", "SEND_EXTERNAL_MESSAGE"],
        "requiresHumanReview": True,
        "executionAuthorized": False,
        "allowedActions": [],
    }


def record_review(packet, proposal, decision, at):
    """Records a human disposition only; never verifies an identity or grants execution."""
    if decision not in {"ACCEPT_RECOMMENDATION", "REJECT_RECOMMENDATION"}:
        raise ValueError("explicit disposition required")
    expected = propose(packet, proposal["issuedAt"])
    if digest(proposal) != digest(expected):
        raise ValueError("proposal or evidence changed")
    if not utc(proposal["issuedAt"]) <= utc(at) < utc(proposal["expiresAt"]):
        raise ValueError("review outside validity window")
    return {
        "schema": "aarm.review-receipt.v1",
        "proposalSha256": digest(proposal),
        "evidenceSha256": proposal["evidenceSha256"],
        "reviewedAt": at,
        "disposition": decision,
        "reviewerIdentityVerified": False,
        "executionAuthorized": False,
        "allowedActions": [],
    }


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=HERE / "incident.payment.json")
    parser.add_argument("--at", required=True, help="Explicit UTC time; historical exercise reproducible")
    parser.add_argument("--proposal", type=Path)
    parser.add_argument("--disposition", choices=["ACCEPT_RECOMMENDATION", "REJECT_RECOMMENDATION"])
    args = parser.parse_args()
    packet = read(args.packet)
    if bool(args.proposal) != bool(args.disposition):
        parser.error("--proposal and --disposition must be used together")
    result = (record_review(packet, read(args.proposal), args.disposition, args.at)
              if args.proposal else propose(packet, args.at))
    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
