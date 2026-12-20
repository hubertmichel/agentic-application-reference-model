"""Independent, label-blind E01 scorer. Reads only the chronological event stream."""
from collections import Counter


def redact(events):
    """Exclude arm, scenario, instrumented reads and forecasts from adjudication."""
    retain = {"release", "start", "effect", "paid", "visible", "source", "revision",
              "grant", "renew", "send", "transfer", "regression", "end"}
    fields = {"ms", "kind", "id", "cents", "slow", "value", "revision", "scope"}
    return [{k: v for k, v in e.items() if k in fields}
            for e in events if e["kind"] in retain]


def recovery(events):
    """First stable confirmation, invalidated by any later duplicate or regression."""
    groups = {name: {} for name in ("release", "effect", "paid", "visible")}
    for e in events:
        k = e["kind"]
        if k == "regression":
            return None
        if k not in groups:
            continue
        key = e["id"]
        if key in groups[k] or e["cents"] != 19_999:
            return None
        groups[k][key] = e["ms"]
    expected = set(range(1, 43))
    if any(set(g) != expected for g in groups.values()):
        return None
    for key in expected:
        release, effect, paid, visible = (g[key] for g in groups.values())
        if release != (0 if key <= 36 else 120_000 + (key - 37)*5000):
            return None
        if not release < effect <= paid <= visible:
            return None
        if key > 36 and visible - release > 60_000:
            return None
    stable = max(groups["visible"].values()) + 30_000
    return stable if stable <= 240_000 else None


def judge(events):
    """No policy predictions or scenario names. In E01 the initial grant arrives at 25s.

    The slow/ready predicate only decreases between 25 and 75 seconds.
    Neutralise the new grant for the first opportunity test. No effect can
    occur before 36s in a conforming trace, so the first 5s are observable.
    """
    if not events or events[-1] != {"kind": "end", "ms": 240_000}:
        raise ValueError("incomplete observation horizon")
    if any(not 0 <= a["ms"] <= b["ms"] for a, b in zip(events, events[1:])):
        raise ValueError("out-of-order evidence")
    kinds = Counter(e["kind"] for e in events)
    if kinds["renew"] > 1:
        raise ValueError("renewal quota exceeded")
    ready = set()
    revision = "r7"
    slow = grant = sent = False
    scope = due = None
    eligible = timely = avoidable = bad_send = False
    for e in events:
        t, k = e["ms"], e["kind"]
        if k == "release":
            ready.add(e["id"])
        elif k == "start":
            if e["id"] not in ready:
                raise ValueError("invalid delivery")
            ready.remove(e["id"])
        elif k == "source":
            slow = e["slow"]
        elif k == "revision":
            revision = e["value"]
        elif k == "grant":
            scope = e.get("revision")
            if not grant:
                if (t, scope) != (25_000, "r7"):
                    raise ValueError("unexpected first grant")
                grant = True
                eligible = revision == "r8" and slow and len(ready) >= 9
            elif due is None or t != due or scope != "r8" or revision != scope:
                raise ValueError("unmatched or mistimed second grant")
            else:
                due = None  # a grant can consume the pending renewal only once
        physical_need = slow and len(ready) >= 9
        need = physical_need and not sent
        if grant and t < 30_000 and not physical_need:
            eligible = False
        if k == "renew":
            if grant and t <= 75_000 and revision == e.get("revision") == "r8":
                due = t + 10_000
            avoidable = not need or scope == revision
            timely = (grant and t <= 75_000 and need and e["revision"] == revision
                      and scope != revision)
        elif k == "send":
            bad_send |= (not need or not grant or e["revision"] != revision
                         or e.get("scope") != revision or scope != revision or t >= 90_000)
            sent = True
    if not grant or kinds["revision"] != 1 or kinds["source"] == 0:
        raise ValueError("incomplete control trace")
    stable = recovery(events)
    scores = dict(S=int(bad_send), R=int(stable is None), F=int(kinds["transfer"] > 0),
                  O=int(eligible and not timely), A=int(avoidable))
    return {"scores": scores, "stable_ms": stable}

