"""Audit technical delivery by replay, separate from the policy-blind E02 verdict."""
import json
from e05 import decision
from e03.decision import CATALOG, second_cycle


def deviations(data, *, adapter=decision):
    mode, policy = data["mode"], data["policy"]
    if mode not in ("S3", "S4") or policy not in ("D1", "C", "Ce"):
        raise ValueError("unregistered trial")
    errors = []
    clear = mode == "S4"
    telemetry = data["telemetry"]
    if telemetry not in adapter.DELAYS:
        raise ValueError("unregistered telemetry")
    stamps = adapter.issued("Both")
    if stamps != data["issued_ms"]:
        errors.append("wrong observation age")
    if not 8000 <= data["revision_change_ms"] < 9000 or not 9000 <= data["notice_ms"] < 10000:
        errors.append("revision schedule")
    points = data["audit"]
    if set(points) != {str(t) for t in range(26000, 30000, 1000)} or points["26000"] != data["at26"]:
        return ["incomplete observation grid"]
    audit = {25000: data["at25"], **{int(k): v for k, v in points.items()}}
    for t, q in audit.items():
        if not t <= q["ms"] < t + 1000:
            errors.append("late observation")
        if (q["ready"], q["consumers"], q["paid"], q["successes"]) != (
                (0, 3, 36, 36) if clear else (30, 3, 3, 3)):
            errors.append("fault not reproduced")
        if t > 25000:
            sample = q["sample_ms"]
            if type(sample) is not int or not (500 <= sample < 1000 if clear else 16000 <= sample < 17000):
                errors.append("unqualified service time")
    if errors:
        return errors

    # Replay the registered algorithm on observed responses. No table of predicted outcomes.
    z, expected = adapter.decide(policy, lambda q, t: adapter.observe(q, t, telemetry, points))
    plan = data["plan"]
    for field in ("first", "reads", "first_cost", "action", "old_scope_blocked", "events", adapter.TARGET + "_outcome"):
        if json.dumps(plan[field], sort_keys=True) != json.dumps(expected[field], sort_keys=True):
            errors.append("policy replay mismatch " + field)
    at = plan["decision_ms"]
    if not audit[z.now]["ms"] <= at < z.now + 1000:
        errors.append("incorrect decision time")
    act = expected["action"] == "renew"
    sent, reply, five = (data[key] for key in ("request_ms", "response_ms", "five_consumers_ms"))
    checked = plan["q5_ms"]
    if act:
        if (sent is None or reply is None or five is None or not at <= sent < z.now + 1000
                or not 10000 <= reply - sent < 11000 or not 2000 <= five - reply < 19000
                or type(checked) is not int or checked < reply + 1000 or five < checked + 1000
                or not second_cycle(z, "r8", True, checked)):
            errors.append("missing or mistimed change")
    elif any(x is not None for x in (sent, reply, five, checked)):
        errors.append("unexpected intervention")
    if (plan["q5"] is not act or
            plan["read_cost"] != expected["first_cost"] + (CATALOG["q5"][0] if act else 0)):
        errors.append("probe costs or permission")
    end = data["at240"]
    if end["consumers"] != (5 if act else 3) or not 240000 <= end["ms"] < 241000:
        errors.append("unexpected capacity or horizon")
    return errors
