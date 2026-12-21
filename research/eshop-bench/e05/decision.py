"""E05. Only the transport sees the assigned telemetry condition."""
from dataclasses import replace
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e04.decision import initial, issued, project
from policies import CATALOG, View, choose, ingest, may_send

EXPERIMENT = "e05"
TARGET = "q1"
DELAYS = {"Nominal": 1000, "Delayed": 2000, "Lost": CATALOG["q1"][1], "Conflict": 1000}


def due(query, start, telemetry):
    if telemetry not in DELAYS or query not in ("q1", "q2"):
        raise ValueError("unregistered transport")
    return start + (DELAYS[telemetry] if query == "q1" else 1000)


def classify(query, reports, at):
    if not reports:
        return "timeout"
    if any(not 0 <= at - r["produced_ms"] <= CATALOG[query][2] for r in reports):
        return "stale"
    if any(r["value"] != reports[0]["value"] for r in reports[1:]):
        return "conflict"
    return "ok"


def observe(query, start, telemetry, audit):
    """Apply one controlled perturbation at the read boundary, never to the audit."""
    at = due(query, start, telemetry)
    point = audit[str(at)]
    clock = point["ms"]
    if not at <= clock < at + 1000:
        raise ValueError("out of slot")
    if query == "q2":
        reports = [dict(produced_ms=clock, value=project(query, point))]
    elif telemetry == "Lost":
        reports = []
    elif telemetry == "Delayed":
        # The cached message keeps both its original value and timestamp.
        reports = [dict(produced_ms=issued("Both")["q1"], value=list(View().facts[0][1]))]
    else:
        ready, reserved = project(query, point)
        reports = [dict(produced_ms=clock, value=[ready, reserved])]
        if telemetry == "Conflict":
            # A synthetic replica of the SAME queue at the SAME instant.
            reports.append(dict(produced_ms=clock, value=[0, 0] if ready else [30, 3]))
    return dict(query=query, started_ms=start, due_ms=at,
                received_ms=clock if reports else None, reports=reports,
                outcome=classify(query, reports, clock))


def apply_read(z, q, event):
    at = event["due_ms"]
    reports = event["reports"]
    received = event["received_ms"]
    price, timeout, _ = CATALOG[q]
    if (q not in z.candidates() or q != event["query"] or z.now != event["started_ms"]
            or not z.now < at <= z.now + timeout
            or (not reports and (received is not None or at != z.now + timeout))
            or (reports and not at <= received < min(at + 1000, z.now + timeout))
            or event["outcome"] != classify(q, reports, received if reports else at)):
        raise ValueError("invalid delivery")
    if event["outcome"] == "ok":
        if at != z.now + 1000:
            raise ValueError("unsupported nominal time")
        value = reports[0]["value"]
        return ingest(z, q, tuple(value) if q == "q1" else value)
    # No usable information. The old fact remains expired. Do not retry or
    # condition the posterior on a fault or on the independent audit.
    if z.get(q) is not None:
        raise ValueError("expected an expired fact")
    return replace(z, now=at, attempted=z.attempted + (q,),
                   budget=z.budget - price, quota=z.quota - 1)


def decide(policy, read):
    if policy not in ("D1", "C", "Ce"):
        raise ValueError("unregistered arm")
    started = time.perf_counter_ns()
    z = initial(issued("Both"))
    elapsed = 0
    events = []
    while True:
        action, _ = choose(z, policy)
        if action in ("renew", "abandon", "transfer"):
            break
        if action not in ("q1", "q2") or len(events) >= 2:
            raise ValueError("unexpected first cycle")
        elapsed += time.perf_counter_ns() - started
        event = read(action, z.now)
        started = time.perf_counter_ns()
        z = apply_read(z, action, event)
        events.append(event)
    elapsed += time.perf_counter_ns() - started
    if may_send(z):
        raise ValueError("stale authorization reused")
    cost = View().budget - z.budget
    q1 = next((e["outcome"] for e in events if e["query"] == "q1"), "not_requested")
    return z, dict(first=z.attempted[0], reads=list(z.attempted), events=events,
                   first_cost=cost, read_cost=cost, action=action, compute_ns=elapsed,
                   q5=False, old_scope_blocked=True, q1_outcome=q1)
