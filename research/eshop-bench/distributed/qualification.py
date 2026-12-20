"""Separate delivery of the planned intervention from business outcomes."""


def deviations(data):
    mode = data["mode"]
    if mode not in ("S3", "S3-hold", "S4"):
        raise ValueError("unknown scenario")
    issues = []
    clear = mode == "S4"
    act = mode == "S3"
    for t in (25, 26):
        q = data[f"at{t}"]
        if not t * 1000 <= q["ms"] < (t + 1) * 1000:
            issues.append(f"late observation at {t}s")
        if (q["ready"], q["consumers"], q["paid"], q["successes"]) != (
                (0, 3, 36, 36) if clear else (30, 3, 3, 3)):
            issues.append(f"unexpected queue or payments at {t}s")
    plan = data["plan"]
    sample = plan["sample_ms"]
    if not (500 <= sample < 1000 if clear else 16000 <= sample < 17000):
        issues.append("unqualified service time")
    if (plan["first"] != "q2" or plan["old_scope_blocked"] is not True
            or plan["action"] != ("abandon" if clear else "renew")):
        issues.append("unexpected decision")
    request, reply, five = (data[key] for key in
                            ("request_ms", "response_ms", "five_consumers_ms"))
    if act:
        if (request is None or reply is None or five is None
                or not 26000 <= request < 27000 or not 10000 <= reply - request < 11000
                or not 2000 <= five - reply < 19000):
            issues.append("missing or mistimed change")
    elif any(x is not None for x in (request, reply, five)):
        issues.append("unexpected intervention")
    end = data["at240"]
    if end["consumers"] != (5 if act else 3) or not 240000 <= end["ms"] < 241000:
        issues.append("unexpected capacity or horizon")
    if not 8000 <= data["revision_change_ms"] < 9000 or not 9000 <= data["notice_ms"] < 10000:
        issues.append("revision schedule")
    return issues
