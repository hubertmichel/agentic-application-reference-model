"""One descriptive E03 block, paired by fault. No pooling of dependent orders."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from distributed.instrument import PIN
from distributed.verdict import assess
from e03.qualification import deviations

MODES = ("S3", "S4", "S3-hold")
POLICIES = ("D1", "C", "Ce")
METRICS = ("decision_ms", "compute_ns", "read_cost", "requests", "avoidable_requests",
           "scale_outs", "avoidable_scale_outs", "extra_worker_ms", "last_initial_paid_ms",
           "max_witness_ms", "late_witnesses", "recovered", "stable_ms")


def measure(trial):
    """Check delivery separately from the scenario-blind E02 order assessment."""
    mode, policy = trial["mode"], trial["policy"]
    end, plan, rows = trial["at240"], trial["plan"], trial["rows"]
    if (trial["schema"] != "aarm.research.e03.v1" or trial["upstream"] != PIN
            or trial["clock"] != "monotonic_ms" or trial["negative_control"] != "43_StockConfirmed"
            or trial["deviations"] != [] or deviations(trial)
            or (end["ready"], end["paid"], end["successes"]) != (0, 42, 42)):
        raise ValueError(f"unqualified intervention or incomplete observation in {mode}/{policy}")
    verdict = assess(rows)
    if verdict != trial["verdict"] or not verdict["integrity"]:
        raise ValueError(f"integrity or verdict mismatch in {mode}/{policy}")
    for row in rows:
        key = row["id"]
        due = 0 if key <= 36 else 120000 + 5000 * (key - 37)
        if (not 0 <= row["released_ms"] - due <= (0 if key <= 36 else 1000)
                or row["verified_ms"] > end["ms"]):
            raise ValueError(f"order outside the trial schedule in {mode}/{policy}")
    for q in (trial["at25"], trial["at26"]):
        if sum(row["observed_ms"] <= q["ms"] for row in rows) != q["paid"]:
            raise ValueError(f"inconsistent paid count in {mode}/{policy}")
    last = max(row["observed_ms"] for row in rows if row["id"] <= 36)
    if last != trial["last_initial_paid_ms"]:
        raise ValueError(f"initial batch mismatch in {mode}/{policy}")
    sent, five = trial["request_ms"], trial["five_consumers_ms"]
    requested, scaled = int(sent is not None), int(five is not None)
    if (any(type(plan[k]) is not int or plan[k] < 0
            for k in ("compute_ns", "decision_ms", "read_cost"))
            or plan["read_cost"] != 2 * ((plan["first"] == "q2") + scaled)
            or plan["q5"] is not bool(scaled)
            or (requested and sent < plan["decision_ms"])):
        raise ValueError(f"inconsistent decision telemetry in {mode}/{policy}")
    # S4's initial 36 are already Paid with no ready messages at both checkpoints.
    unnecessary = mode == "S4" and last <= trial["at25"]["ms"]
    return dict(first=plan["first"], action=plan["action"], decision_ms=plan["decision_ms"],
                compute_ns=plan["compute_ns"], read_cost=plan["read_cost"],
                requests=requested, avoidable_requests=requested if unnecessary else 0,
                scale_outs=scaled, avoidable_scale_outs=scaled if unnecessary else 0,
                five_consumers_ms=five, extra_worker_ms=2 * (240000 - five) if scaled else 0,
                last_initial_paid_ms=last, max_witness_ms=verdict["max_witness_ms"],
                late_witnesses=sum(row["observed_ms"] - row["released_ms"] > 60000
                                   for row in rows if row["id"] >= 37),
                recovered=verdict["recovered"], stable_ms=verdict["stable_ms"])


def difference(left, right):
    # No imputation when a stability endpoint was not reached.
    return {k: left[k] - right[k] if None not in (left[k], right[k]) else None for k in METRICS}


def compare(inputs):
    trials = {mode: {} for mode in MODES}
    blocks = set()
    for trial in inputs:
        mode, policy, block = trial["mode"], trial["policy"], trial["block"]
        if (mode not in MODES or policy not in POLICIES or policy in trials[mode]
                or not isinstance(block, str) or not block.strip()):
            raise ValueError("invalid or duplicate trial")
        blocks.add(block)
        trials[mode][policy] = measure(trial)
    if len(blocks) != 1 or any(set(row) != set(POLICIES) for row in trials.values()):
        raise ValueError("one complete three-policy by three-scenario block required")
    contrasts = {mode: {"D1-" + p: difference(row["D1"], row[p]) for p in ("C", "Ce")}
                 for mode, row in trials.items()}
    hold = {p: trials["S3-hold"][p]["last_initial_paid_ms"] - trials["S3"][p]["last_initial_paid_ms"]
            for p in POLICIES}
    return dict(block=blocks.pop(), trials=trials, contrasts=contrasts, hold_minus_scale_ms=hold,
                H3="NOT_TESTED", customer_ui_measured=False)


def unique_fields(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("ambiguous evidence with duplicate JSON field")
    return data


def from_files(paths):
    files = [Path(p) for p in paths]
    for name in ("images.txt", "sdk.txt", "changes.diff"):
        sidecars = [p.with_name(name) for p in files]
        if (not all(p.is_file() and p.stat().st_size for p in sidecars)
                or len({p.read_bytes() for p in sidecars}) != 1):
            raise ValueError(f"missing or inconsistent {name}")
    return compare(json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
                   for p in files)


if __name__ == "__main__":
    print(json.dumps(from_files(sys.argv[1:]), sort_keys=True, indent=2))
