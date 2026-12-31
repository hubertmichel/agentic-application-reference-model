"""Mirror E05 by perturbing handler time only. The E01 chooser stays blind."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e04.decision import initial, issued, project
from e05.decision import apply_read, classify, decide as run_policy
from policies import CATALOG, View

EXPERIMENT = "e06"
TARGET = "q2"
DELAYS = {"Nominal": 1000, "Delayed": 2000, "Lost": CATALOG[TARGET][1], "Conflict": 1000}


def due(query, start, telemetry):
    if telemetry not in DELAYS or query not in ("q1", "q2"):
        raise ValueError("unregistered transport")
    return start + (DELAYS[telemetry] if query == TARGET else 1000)


def observe(query, start, telemetry, audit):
    """Simulate delivery at the controller boundary. Do not edit the audit."""
    at = due(query, start, telemetry)
    point = audit[str(at)]
    clock = point["ms"]
    if not at <= clock < at + 1000:
        raise ValueError("out of slot")
    if query == "q1":
        reports = [dict(produced_ms=clock, value=list(project(query, point)))]
    elif telemetry == "Lost":
        reports = []
    elif telemetry == "Delayed":
        reports = [dict(produced_ms=issued("Both")[TARGET], value=View().facts[1][1])]
    else:
        slow = project(query, point)
        reports = [dict(produced_ms=clock, value=slow)]
        if telemetry == "Conflict":
            reports.append(dict(produced_ms=clock, value=not slow))
    return dict(query=query, started_ms=start, due_ms=at,
                received_ms=clock if reports else None, reports=reports,
                outcome=classify(query, reports, clock))


def decide(policy, read):
    # Only change the reported exposure after the common controller has stopped.
    z, plan = run_policy(policy, read)
    del plan["q1_outcome"]
    plan["q2_outcome"] = next((e["outcome"] for e in plan["events"]
                               if e["query"] == TARGET), "not_requested")
    return z, plan
