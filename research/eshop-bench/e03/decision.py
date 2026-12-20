"""Run the actual E01 policies on the common information available at 25 s."""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from policies import CATALOG, View, choose, ingest, may_send


def decide(policy, read_q2):
    if policy not in ("D1", "C", "Ce"):
        raise ValueError("unregistered policy")
    start = time.perf_counter_ns()
    z = View()
    first, gains = choose(z, policy)
    sample = None
    action = first
    compute = 0
    if first == "q2":
        compute = time.perf_counter_ns() - start
        sample = read_q2()  # only this path waits for the 26 s observation
        start = time.perf_counter_ns()
        if type(sample) is not int or sample <= 0:
            raise ValueError("invalid handler sample")
        z = ingest(z, first, sample >= 8000)
        action, _ = choose(z, policy)
    compute += time.perf_counter_ns() - start
    if action not in ("renew", "abandon") or may_send(z):
        raise ValueError("unexpected decision or reuse of the stale grant")
    return z, dict(first=first, sample_ms=sample, action=action, compute_ns=compute,
                   old_scope_blocked=True, read_cost=View().budget-z.budget,
                   q5=False, gains={q: round(v, 6) for q, v in gains.items()})


def second_cycle(z, scope, permitted, decision_ms):
    """Common E01 continuation. Starts one second earlier after an immediate renewal."""
    if scope != "r8" or permitted is not True:
        return False
    if not z.now + 11000 <= decision_ms < z.now + 13000:
        return False
    grant = z.grant()
    if choose(grant, "D1")[0] != "q5":
        return False
    checked = ingest(grant, "q5", permitted)
    return choose(checked, "D1")[0] == "present" and may_send(checked)
