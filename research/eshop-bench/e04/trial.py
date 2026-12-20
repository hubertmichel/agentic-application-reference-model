"""E04 uses the same disposable lab and clock as E02, one policy per host."""
import json
import os
from pathlib import Path
from contextlib import suppress
import sys
import time

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / "distributed"), str(BASE)]
from run import Lab, PAYMENT, require, wait_until
from e04.decision import decide, project, issued
from e03.decision import second_cycle, CATALOG
from e04.qualification import deviations


class Trial(Lab):
    def capture_at(self, t):
        if t in self.points:
            return self.points[t]
        self.until(t)
        paths = [p for p in self.tmp.glob("latency-*") if p.suffix != ".tmp"]
        require(paths, "injection measurement unavailable")
        sample = int(max(paths, key=lambda p: p.stat().st_mtime_ns).read_text())
        point = dict(self.snapshot(), sample_ms=sample)
        self.points[t] = point
        require(point["ms"] < t + 1000 and point["consumers"] == 3, "invalid audit time or capacity")
        return point

    def intervene(self, mode):
        self.points = {}
        z, plan = decide(self.policy, self.stamps, lambda q, t: project(q, self.capture_at(t)))
        plan["decision_ms"] = self.now()
        plan["q5_ms"] = None
        self.plan = plan
        sent = self.now() if plan["action"] == "renew" else None
        # Audit both moments, including any not requested by the controller.
        after = self.capture_at(26000)
        self.capture_at(27000)
        print("First cycle:", self.policy, self.stamps, plan, flush=True)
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


def retain_partial(lab, out, mode, freshness, reason):
    # No raw exception text, process logs or connection strings in the artifact.
    partial = dict(schema="aarm.research.e04.partial", eligible=False, mode=mode,
                   policy=lab.policy, freshness=freshness, error=type(reason).__name__,
                   points=getattr(lab, "points", {}), plan=getattr(lab, "plan", None))
    with suppress(OSError, TypeError, ValueError):
        (out / "partial-audit.json").write_text(json.dumps(partial, indent=2)+"\n")


def main(mode, out, tmp, policy, freshness):
    require(mode in ("S3", "S4"), "unregistered E04 mode")
    require(policy in ("D1", "C", "Ce"), "unknown policy")
    lab = Trial(tmp)
    lab.policy = policy
    lab.stamps = issued(freshness)
    try:
        lab.setup()
        result = lab.exercise(mode)
        block = os.getenv("GITHUB_RUN_ID", "local") + "-" + os.getenv("GITHUB_RUN_ATTEMPT", "1")
        result.update(schema="aarm.research.e04.v1", policy=policy, block=block,
                      issued_ms=lab.stamps, freshness=freshness,
                      audit_sample_ms=lab.points[26000]["sample_ms"], audit27=lab.points[27000])
        result["deviations"] = deviations(result)
        (out / "evidence.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
        print("E04_SUMMARY", json.dumps({k:v for k,v in result.items() if k != "rows"}))
        require(not result["deviations"], str(result["deviations"]))
        require(result["verdict"]["integrity"], "lost, duplicate or invalid payment")
        require(result["at240"]["ready"] == 0, "backlog at horizon")
    except Exception as error:
        retain_partial(lab, out, mode, freshness, error)
        with suppress(Exception):
            lab.close(True)
        raise
    else:
        lab.close(False)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], sys.argv[5])
