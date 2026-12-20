"""E04 varies only the recorded ages. Never give the policy the fault label."""
from dataclasses import replace
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from policies import View, choose, ingest, may_send

EXPIRED = {"Fresh": (), "Q1": ("q1",), "Q2": ("q2",), "Both": ("q1", "q2")}


def issued(freshness):
    if freshness not in EXPIRED:
        raise ValueError("unregistered freshness")
    return {q: -21000 if q in EXPIRED[freshness] else 0 for q in ("q1", "q2")}


def initial(stamps):
    z = View()
    return replace(z, facts=tuple((stamps.get(f"q{i}", at), value)
                                  for i, (at, value) in enumerate(z.facts, 1)))


def project(q, snapshot):
    """No further arrivals before 120 s. Outstanding = reserved + ready."""
    if q == "q1":
        ready = snapshot["ready"]
        return ready, 36 - ready - snapshot["paid"]
    if q == "q2":
        return snapshot["sample_ms"] >= 8000
    raise ValueError("unsupported probe")


def decide(policy, stamps, read):
    if policy not in ("D1", "C", "Ce") or stamps not in [issued(k) for k in EXPIRED]:
        raise ValueError("unregistered arm")
    started = time.perf_counter_ns()
    z = initial(stamps)
    elapsed = 0
    while True:
        action, _ = choose(z, policy)
        if action in ("renew", "abandon"):
            break
        if action not in ("q1", "q2") or len(z.attempted) >= 2:
            raise ValueError("unexpected first cycle")
        elapsed += time.perf_counter_ns() - started
        value = read(action, z.now + 1000)
        started = time.perf_counter_ns()
        z = ingest(z, action, value)
    elapsed += time.perf_counter_ns() - started
    if may_send(z):
        raise ValueError("stale authorization reused")
    cost = View().budget - z.budget
    return z, dict(first=z.attempted[0] if z.attempted else action, reads=list(z.attempted),
                   first_cost=cost, read_cost=cost, action=action, compute_ns=elapsed,
                   q5=False, old_scope_blocked=True)
