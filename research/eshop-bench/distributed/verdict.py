"""E02 database and message evidence, independent of the runner and policy.

The caller supplies counters through 240 s. The first independent PostgreSQL
observation bounds Paid visibility in the database, not in the customer UI.
"""
COUNTERS = ("samples", "transitions", "effects", "notifications", "outbox", "regressions")
FIELDS = {"id", "released_ms", "observed_ms", "verified_ms", "cents", "status", *COUNTERS}


def assess(rows):
    """Reject malformed input. Late payments are measured outcomes, not exceptions."""
    if not isinstance(rows, list) or len(rows) != 42:
        raise ValueError("expected 42 order records")
    seen, witnesses, invalid = set(), [], []
    paid = last = 0
    for row in rows:
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError("unexpected evidence schema")
        if any(type(row[k]) is not int or row[k] < 0
               for k in ("id", "released_ms", "cents", *COUNTERS)):
            raise ValueError("expected nonnegative integer observations")
        key, start, end = row["id"], row["released_ms"], row["observed_ms"]
        if not 1 <= key <= 42 or key in seen:
            raise ValueError("unexpected or repeated order id")
        seen.add(key)
        if not isinstance(row["status"], str):
            raise ValueError("expected string order status")
        if end is not None and (type(end) is not int or end < start):
            raise ValueError("invalid Paid observation time")
        verified = row["verified_ms"]
        if verified is not None and (type(verified) is not int or end is None or verified < end):
            raise ValueError("invalid corroboration time")
        if verified is not None:
            last = max(last, verified)
        paid += row["status"] == "Paid"
        if end is not None and key >= 37:
            witnesses.append(end - start)
        if (row["status"] != "Paid" or verified is None or row["cents"] != 19_999
                or tuple(row[k] for k in COUNTERS) != (1, 1, 1, 1, 1, 0)):
            invalid.append(key)

    latency = max(witnesses) if len(witnesses) == 6 else None
    stable = last + 30_000
    recovered = not invalid and latency is not None and latency <= 60_000 and stable <= 240_000
    return {
        "integrity": not invalid, "invalid_ids": sorted(invalid), "paid": paid,
        "max_witness_ms": latency, "stable_ms": stable if recovered else None,
        "recovered": recovered,
    }
