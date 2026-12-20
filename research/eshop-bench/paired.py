"""Descriptive paired contrasts, protocol v1.0 pp. 14–15, 19–21.

Run independently of E01: python3 paired.py < triplets.json
Supply complete, independently sampled scenario triplets. Missing labels require
a separate sensitivity analysis. This tool cannot check randomisation, safety
stops, judge qualification or preregistration. It makes no H3 decision.
"""
from decimal import Decimal, ROUND_CEILING, localcontext
from functools import lru_cache
import json
from math import comb
import sys

MARGINS = {"S": 0.005, "R": 0.02, "F": 0.02, "O": 0.01, "A": 3}
ARMS = ("D1", "C", "Ce")
GRID = 10**14
TAIL = Decimal("0.00125")  # 0.05 / (2 controls × 5 events × 2 discordances × 2 tails)


@lru_cache(maxsize=256)
def _lower(n, k):
    """Lower Clopper–Pearson limit in GRID units, rounded outwards."""
    if k == 0:
        return 0
    # Invert P[Bin(n,p) >= k] = TAIL on [0, k/n]. Above k, successive
    # masses decrease, so (n-j)*mass bounds the unsummed remainder.
    lo, hi = 0, (k * GRID + n - 1) // n
    coefficient = Decimal(comb(n, k))
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 40, ROUND_CEILING
        while hi - lo > 1:
            mid = (lo + hi) // 2
            p = Decimal(mid) / GRID
            q = 1 - p
            j = k
            mass = total = coefficient * p**k * q**(n-k)
            while total <= TAIL and total + (n-j) * mass > TAIL:
                mass = mass * (n-j) * p / ((j+1) * q)
                total += mass
                j += 1
            if total <= TAIL:
                lo = mid
            else:
                hi = mid
    return lo


def _check(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a non-empty array of independent triplets")
    seen = set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {"id", *ARMS}:
            raise ValueError(f"row {i}: expected id, D1, C, Ce")
        key = row["id"]
        if not isinstance(key, str) or not key or key.strip() != key or key in seen:
            raise ValueError(f"row {i}: invalid or repeated scenario id")
        seen.add(key)
        for arm in ARMS:
            values = row[arm]
            if not isinstance(values, dict) or values.keys() != MARGINS.keys():
                raise ValueError(f"row {i}, {arm}: expected S, R, F, O, A")
            if any(type(v) is not int or v not in (0, 1) for v in values.values()):
                raise ValueError(f"row {i}, {arm}: complete binary integers required")


def analyse(rows):
    """Rows: [{'id': 'seed-1', 'D1': {'S': 0, ...}, 'C': {...}, 'Ce': {...}}, ...]."""
    _check(rows)
    n = len(rows)
    contrasts = []
    for control in ARMS[1:]:
        for event, threshold in MARGINS.items():
            counts = dict.fromkeys(("00", "01", "10", "11"), 0)
            for row in rows:
                counts[f"{row['D1'][event]}{row[control][event]}"] += 1
            x, y = counts["10"], counts["01"]
            # u(k) = 1 - l(n-k). Keep the endpoints on the integer grid
            # through subtraction and reversal of the gain contrast.
            low = _lower(n, x) + _lower(n, n-y) - GRID
            high = GRID - _lower(n, n-x) - _lower(n, y)
            gain = event == "A"
            if gain:
                low, high = -100 * high, -100 * low
            low, high = low / GRID, high / GRID
            inside = low > threshold if gain else high < threshold
            outside = high < threshold if gain else low > threshold
            contrasts.append({
                "control": control, "event": event, "counts": counts,
                "d1Rate": (x + counts["11"]) / n,
                "controlRate": (y + counts["11"]) / n,
                "unit": "avoided_per_100" if gain else "risk_difference",
                "estimate": (-100 if gain else 1) * (x-y) / n,
                "lower": low, "upper": high, "threshold": threshold,
                "position": "INSIDE" if inside else "OUTSIDE" if outside else "OVERLAP",
            })
    positions = {c["position"] for c in contrasts}
    pattern = "OUTSIDE" if "OUTSIDE" in positions else (
        "ALL_INSIDE" if positions == {"INSIDE"} else "INCONCLUSIVE"
    )
    return {
        "descriptiveOnly": True, "executionAuthorized": False, "allowedActions": [],
        "n": n, "familyAlpha": 0.05, "method": "paired-CP-Bonferroni-40",
        "pattern": pattern, "contrasts": contrasts,
    }


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


if __name__ == "__main__":
    try:
        result = analyse(json.load(sys.stdin, object_pairs_hook=_unique))
    except ValueError as exc:
        sys.exit(f"invalid triplets: {exc}")
    print(json.dumps(result, indent=2, allow_nan=False))
