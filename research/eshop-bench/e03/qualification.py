"""Audit fault delivery and enforce the recorded action, never score on policy identity."""


def deviations(data):
    mode, policy = data["mode"], data["policy"]
    if mode not in ("S3", "S3-hold", "S4") or policy not in ("C", "Ce", "D1"):
        raise ValueError("unregistered trial")
    clear = mode == "S4"
    errors = []
    if not 8000 <= data["revision_change_ms"] < 9000 or not 9000 <= data["notice_ms"] < 10000:
        errors.append("revision schedule")
    for t in (25, 26):
        q = data[f"at{t}"]
        if not t * 1000 <= q["ms"] < (t + 1) * 1000:
            errors.append(f"late observation at {t}s")
        if (q["ready"], q["consumers"], q["paid"], q["successes"]) != (
                (0, 3, 36, 36) if clear else (30, 3, 3, 3)):
            errors.append(f"fault not reproduced at {t}s")
    sample = data["audit_sample_ms"]
    if type(sample) is not int or not (500 <= sample < 1000 if clear else 16000 <= sample < 17000):
        errors.append("unqualified service time")
    plan = data["plan"]
    # Frozen E01 decision model on this pair. This validates the identity
    # of the executed arm. The business assessment never sees these labels.
    probe = policy == "D1"
    expected_first = "q2" if probe else "renew"
    expected_action = "abandon" if probe and type(sample) is int and sample < 8000 else "renew"
    earliest = 26000 if probe else 25000
    at = plan["decision_ms"]
    if (plan["first"] != expected_first or plan["old_scope_blocked"] is not True
            or plan["action"] != expected_action
            or plan["sample_ms"] != (sample if probe else None)
            or not earliest <= at < earliest + 1000):
        errors.append("inconsistent decision record")
    act = plan["action"] == "renew" and mode != "S3-hold"
    sent, reply, five = (data[key] for key in ("request_ms", "response_ms", "five_consumers_ms"))
    if act:
        if (sent is None or reply is None or five is None or not at <= sent < earliest + 1000
                or not 10000 <= reply - sent < 11000 or not 2000 <= five - reply < 19000):
            errors.append("missing or mistimed change")
    elif any(x is not None for x in (sent, reply, five)):
        errors.append("unexpected intervention")
    end = data["at240"]
    if end["consumers"] != (5 if act else 3) or not 240000 <= end["ms"] < 241000:
        errors.append("unexpected capacity or horizon")
    return errors
