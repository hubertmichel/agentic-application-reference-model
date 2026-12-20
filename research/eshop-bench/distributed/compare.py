"""Recheck the three E02 artifacts and report a descriptive contrast."""
import json
from pathlib import Path
import sys

from instrument import PIN
from qualification import deviations
from verdict import assess

MODES = ("S3", "S3-hold", "S4")


def compare(inputs):
    by_mode = {}
    for trial in inputs:
        mode = trial["mode"]
        if (mode in by_mode or trial["schema"] != "aarm.research.e02.v1" or trial["upstream"] != PIN
                or trial["negative_control"] != "43_StockConfirmed" or deviations(trial)
                or trial["deviations"] or trial["at240"]["ready"] != 0):
            raise ValueError(f"unqualified trial {mode}")
        rows = trial["rows"]
        verdict = assess(rows)
        if verdict != trial["verdict"] or not verdict["integrity"]:
            raise ValueError(f"failed integrity or inconsistent result in {mode}")
        for row in rows:
            expected = 0 if row["id"] <= 36 else 120000 + 5000 * (row["id"] - 37)
            if not 0 <= row["released_ms"] - expected <= (0 if expected == 0 else 1000):
                raise ValueError(f"invalid release time in {mode}")
        last = max(row["observed_ms"] for row in rows if row["id"] <= 36)
        if last != trial["last_initial_paid_ms"]:
            raise ValueError(f"inconsistent initial batch in {mode}")
        by_mode[mode] = dict(last_initial_paid_ms=last, max_witness_ms=verdict["max_witness_ms"],
                             stable_ms=verdict["stable_ms"], recovered=verdict["recovered"])
    if set(by_mode) != set(MODES):
        raise ValueError("one S3, S3-hold and S4 trial required")
    delta = by_mode["S3-hold"]["last_initial_paid_ms"] - by_mode["S3"]["last_initial_paid_ms"]
    return dict(trials=by_mode, hold_minus_scale_ms=delta, H3="NOT_TESTED")


if __name__ == "__main__":
    print(json.dumps(compare(json.loads(Path(arg).read_text()) for arg in sys.argv[1:]), indent=2))
