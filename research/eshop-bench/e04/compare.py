"""E04 contrasts within each fault and freshness combination. No order-level inference."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from distributed.instrument import PIN
from distributed.verdict import assess
from e04.qualification import deviations
from policies import CATALOG

MODES = ("S3", "S4")
FRESHNESS = ("Fresh", "Q1", "Q2", "Both")
PAIRS = (("D1", "C"), ("D1", "Ce"), ("Ce", "C"))
POLICIES = ("D1", "C", "Ce")
METRICS = ("read_count", "first_cost", "decision_ms", "compute_ns", "read_cost", "requests", "avoidable_requests",
           "scale_outs", "avoidable_scale_outs", "extra_worker_ms", "last_initial_paid_ms",
           "max_witness_ms", "late_witnesses", "recovered", "stable_ms")


def measure(trial):
    """Check delivery separately from the scenario-blind E02 order assessment."""
    mode, policy, freshness = trial["mode"], trial["policy"], trial["freshness"]
    label = f"{mode}/{freshness}/{policy}"
    end, plan, rows = trial["at240"], trial["plan"], trial["rows"]
    if (trial["schema"] != "aarm.research.e04.v1" or trial["upstream"] != PIN
            or trial["clock"] != "monotonic_ms" or trial["negative_control"] != "43_StockConfirmed"
            or trial["deviations"] != [] or deviations(trial)
            or (end["ready"], end["paid"], end["successes"]) != (0, 42, 42)):
        raise ValueError(f"unqualified intervention or incomplete observation in {label}")
    verdict = assess(rows)
    if verdict != trial["verdict"] or not verdict["integrity"]:
        raise ValueError(f"integrity or verdict mismatch in {label}")
    for row in rows:
        key = row["id"]
        due = 0 if key <= 36 else 120000 + 5000 * (key - 37)
        if (not 0 <= row["released_ms"] - due <= (0 if key <= 36 else 1000)
                or row["verified_ms"] > end["ms"]):
            raise ValueError(f"order outside the trial schedule in {label}")
    for q in (trial["at25"], trial["at26"], trial["audit27"]):
        if sum(row["observed_ms"] <= q["ms"] for row in rows) != q["paid"]:
            raise ValueError(f"inconsistent paid count in {label}")
    last = max(row["observed_ms"] for row in rows if row["id"] <= 36)
    if last != trial["last_initial_paid_ms"]:
        raise ValueError(f"initial batch mismatch in {label}")
    sent, five = trial["request_ms"], trial["five_consumers_ms"]
    requested, scaled = int(sent is not None), int(five is not None)
    reads = plan["reads"]
    if (not isinstance(reads, list) or any(q not in ("q1", "q2") for q in reads)
            or len(set(reads)) != len(reads)):
        raise ValueError(f"invalid probe sequence in {label}")
    if (any(type(plan[k]) is not int or plan[k] < 0
            for k in ("compute_ns", "decision_ms", "first_cost", "read_cost"))
            or plan["first_cost"] != sum(CATALOG[q][0] for q in reads)
            or plan["read_cost"] != plan["first_cost"] + CATALOG["q5"][0] * scaled
            or plan["q5"] is not bool(scaled)
            or (requested and sent < plan["decision_ms"])):
        raise ValueError(f"inconsistent decision telemetry in {label}")
    # Classify avoidability from corroborated history before any intervention.
    unnecessary = last <= trial["at25"]["ms"] and trial["at25"]["ready"] == 0
    return dict(reads=reads, read_count=len(reads), first_cost=plan["first_cost"],
                first=plan["first"], action=plan["action"], decision_ms=plan["decision_ms"],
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
    trials = {mode: {f: {} for f in FRESHNESS} for mode in MODES}
    blocks = set()
    for trial in inputs:
        mode, policy, block = trial["mode"], trial["policy"], trial["block"]
        f = trial["freshness"]
        if (mode not in MODES or f not in FRESHNESS or policy not in POLICIES
                or policy in trials[mode][f] or not isinstance(block, str) or not block.strip()):
            raise ValueError("invalid or duplicate trial")
        blocks.add(block)
        trials[mode][f][policy] = measure(trial)
    if len(blocks) != 1 or any(set(row) != set(POLICIES)
                               for group in trials.values() for row in group.values()):
        raise ValueError("one complete block of 24 trials required")
    contrasts = {}
    for mode, group in trials.items():
        contrasts[mode] = {}
        for f, row in group.items():
            contrasts[mode][f] = {f"{a}-{b}": difference(row[a], row[b]) for a, b in PAIRS}
    return dict(block=blocks.pop(), trials=trials, contrasts=contrasts,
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
