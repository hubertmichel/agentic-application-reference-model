"""E02 acts only inside the ephemeral job. No Azure or production adapter."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from policies import View, choose, ingest, may_send  # noqa: E402


def decide(latency_ms):
    """E01's nominal q2 decision, using only the measured worker sample."""
    z = View()
    first, gains = choose(z, "D1")
    if first != "q2" or type(latency_ms) is not int or latency_ms <= 0:
        raise ValueError("outside E02's qualified observation model")
    z = ingest(z, first, latency_ms >= 8000)
    if may_send(z):
        raise ValueError("r7 approval was reused on r8")
    action, _ = choose(z, "D1")
    if action not in ("renew", "abandon"):
        raise ValueError("unqualified E01 branch")
    return z, {"first": first, "gain": round(gains[first], 6), "sample_ms": latency_ms,
               "action": action, "old_scope_blocked": True}


def check_second(z, scope, permitted, decision_ms):
    """Replay the common E01 second cycle only for a matching timely reply."""
    if scope != "r8" or not 37000 <= decision_ms < 39000:
        return False
    grant = z.grant()
    if choose(grant, "D1")[0] != "q5" or permitted is not True:
        return False
    checked = ingest(grant, "q5", permitted)
    return choose(checked, "D1")[0] == "present" and may_send(checked)
