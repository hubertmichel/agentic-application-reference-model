"""E03 uses the same disposable lab and clock as E02, one policy per host."""
import json
import os
from pathlib import Path
import sys
import time

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / "distributed"), str(BASE)]
from run import Lab, PAYMENT, require, wait_until
from e03.decision import decide, second_cycle, CATALOG
from e03.qualification import deviations


class Trial(Lab):
    def observe(self):
        self.until(26000)
        paths = [p for p in self.tmp.glob("latency-*") if p.suffix != ".tmp"]
        require(paths, "injection measurement unavailable")
        self.sample = int(max(paths, key=lambda p: p.stat().st_mtime_ns).read_text())
        return self.sample

    def intervene(self, mode):
        self.sample = None
        z, plan = decide(self.policy, self.observe)
        plan["decision_ms"] = self.now()
        send = plan["action"] == "renew" and mode != "S3-hold"
        sent = self.now() if send else None
        if self.sample is None:
            self.observe()  # audit only, after the decision and any request
        after = self.snapshot()
        print("26s:", after, "policy:", self.policy, flush=True)
        require(after["ms"] < 27000 and after["consumers"] == 3, "late or invalid snapshot")
        reply = five = None
        if send:
            self.until(sent + 10000)
            reply = self.now()
            self.until(reply + 1000)
            start = time.perf_counter_ns()
            require(second_cycle(z, "r8", True, self.now()), "second-cycle gate")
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


def main(mode, out, tmp, policy):
    require(policy in ("D1", "C", "Ce"), "unknown policy")
    lab = Trial(tmp)
    lab.policy = policy
    try:
        lab.setup()
        result = lab.exercise(mode)
        block = os.getenv("GITHUB_RUN_ID", "local") + "-" + os.getenv("GITHUB_RUN_ATTEMPT", "1")
        result.update(schema="aarm.research.e03.v1", policy=policy, block=block,
                      audit_sample_ms=lab.sample)
        result["deviations"] = deviations(result)
        (out / "evidence.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
        print("E03_SUMMARY", json.dumps({k:v for k,v in result.items() if k != "rows"}))
        require(not result["deviations"], str(result["deviations"]))
        require(result["verdict"]["integrity"], "lost, duplicate or invalid payment")
        require(result["at240"]["ready"] == 0, "backlog at horizon")
    finally:
        lab.close(sys.exc_info()[0] is not None)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
