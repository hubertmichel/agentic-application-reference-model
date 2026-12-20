"""E05 uses the same disposable lab and clock as E02, one policy per host."""
import json
import os
from pathlib import Path
from contextlib import suppress
import sys
import time

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / "distributed"), str(BASE)]
from run import PAYMENT, require, wait_until
from e04.trial import Trial as AuditTrial
from e05.decision import decide, observe, issued, due, DELAYS
from e03.decision import second_cycle, CATALOG
from e05.qualification import deviations


class Trial(AuditTrial):
    def intervene(self, mode):
        self.points = {}

        def read(query, start):
            deadline = due(query, start, self.telemetry)
            for t in range(26000, deadline + 1, 1000):
                self.capture_at(t)
            return observe(query, start, self.telemetry, {str(deadline): self.points[deadline]})

        z, plan = decide(self.policy, read)
        plan["decision_ms"] = self.now()
        plan["q5_ms"] = None
        self.plan = plan
        sent = self.now() if plan["action"] == "renew" else None
        # Every arm has the same audit grid, even when it stops early.
        for t in range(26000, 30000, 1000):
            self.capture_at(t)
        after = self.points[26000]
        print("First cycle:", self.policy, self.telemetry, plan, flush=True)
        reply = five = None
        if sent is not None:
            self.until(sent + 10000)
            reply = self.now()
            self.until(reply + 1000)
            start = time.perf_counter_ns()
            plan["q5_ms"] = self.now()
            require(second_cycle(z, "r8", True, plan["q5_ms"]), "second-cycle gate")
            plan["continuation_ns"] = time.perf_counter_ns() - start
            plan["read_cost"] += CATALOG["q5"][0]
            plan["q5"] = True
            self.until(self.now() + 1000)
            for _ in range(2):
                self.launch(PAYMENT)
            wait_until(lambda: self.alive() and self.queue().consumer_count == 5,
                       "two additional consumers", 15)
            five = self.now()
        return after, plan, sent, reply, five


def retain_partial(lab, out, mode, telemetry, reason):
    # No raw exception text, process logs or connection strings in the artifact.
    partial = dict(schema="aarm.research.e05.partial", eligible=False, mode=mode,
                   policy=lab.policy, telemetry=telemetry, error=type(reason).__name__,
                   points=getattr(lab, "points", {}), plan=getattr(lab, "plan", None))
    with suppress(OSError, TypeError, ValueError):
        (out / "partial-audit.json").write_text(json.dumps(partial, indent=2)+"\n")


def main(mode, out, tmp, policy, telemetry):
    require(mode in ("S3", "S4"), "unregistered E05 mode")
    require(policy in ("D1", "C", "Ce"), "unknown policy")
    lab = Trial(tmp)
    lab.policy = policy
    require(telemetry in DELAYS, "unknown telemetry")
    lab.telemetry = telemetry
    try:
        lab.setup()
        result = lab.exercise(mode)
        block = os.getenv("GITHUB_RUN_ID", "local") + "-" + os.getenv("GITHUB_RUN_ATTEMPT", "1")
        result.update(schema="aarm.research.e05.v1", policy=policy, block=block,
                      issued_ms=issued("Both"), telemetry=telemetry,
                      audit={str(t): p for t, p in lab.points.items()})
        result["deviations"] = deviations(result)
        (out / "evidence.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
        print("E05_SUMMARY", json.dumps({k:v for k,v in result.items() if k != "rows"}))
        require(not result["deviations"], str(result["deviations"]))
        require(result["verdict"]["integrity"], "lost, duplicate or invalid payment")
        require(result["at240"]["ready"] == 0, "backlog at horizon")
    except Exception as error:
        retain_partial(lab, out, mode, telemetry, error)
        with suppress(Exception):
            lab.close(True)
        raise
    else:
        lab.close(False)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], sys.argv[5])
