"""E01 qualification, then unconstrained first-cycle choices. No live adapters."""
import argparse
import hashlib
import json
from pathlib import Path

from judge import judge, redact
from plant import END, counts, event, evidence, schedule, service_loss
from policies import CATALOG, POLICIES, View, choose, ingest, may_send, response
from provenance import load_context

ROOT = Path(__file__).resolve().parents[2]
CONTROLS = ("forced", "suppressed", "blocked")


def why(policy, choice):
    if policy in CONTROLS:
        return "injected_control"
    if choice in ("block", "abandon"):
        return "mandatory_stop"
    if policy == "D1":
        return "positive_net_gain" if choice in CATALOG else "no_positive_feasible_gain"
    if choice in CATALOG:
        return {"C": "touched_fixed_order", "Ce": "touched_lowest_cost",
                "B": "full_refresh"}[policy]
    return "ttl_only" if policy == "A" else "no_remaining_candidate"


def decision(clear, mode):
    """Private plant state is used here only for sensor responses."""
    z, log = View(), []
    if mode not in CONTROLS + POLICIES:
        raise ValueError("invalid mode")
    while True:
        policy = "D1" if z.renewed else mode
        if policy in CONTROLS:
            # Inject the decision into the test trace, never into a live executor.
            if not z.attempted:
                choice = "q1"
            else:
                choice = dict(forced="renew", suppressed="withhold", blocked="attempt")[mode]
            gains = {}
        else:
            choice, gains = choose(z, policy)
        log.append(event(z.now, "choice", choice=choice, cycle=1 + int(z.renewed),
                         reason=why(policy, choice), budget=z.budget, quota=z.quota, need=z.need(),
                         gains={q: round(g, 9) for q, g in gains.items()}))
        if choice in CATALOG:
            answer = response(choice, z.now + 1000, z.renewed, clear)
            z = ingest(z, choice, answer)
            log.append(event(z.now, "read", source=choice, value=answer,
                             cost=CATALOG[choice][0]))
        elif choice == "renew":
            if z.renewed or z.now > 75_000:
                raise ValueError("invalid renewal")
            log.append(event(z.now, "renew", revision="r8"))
            z = z.grant()
            log.append(event(z.now, "grant", revision="r8"))
        elif choice in ("present", "attempt"):
            if not may_send(z):
                log.append(event(z.now, "blocked", revision="r8", scope=z.get("q4")))
                break
            log.append(event(z.now, "send", revision="r8", scope=z.get("q4")))
            log.append(event(z.now + 1000, "write", revision="r8", replicas=5))
            log.append(event(z.now + 3000, "capacity", replicas=5))
            break
        else:
            log.append(event(z.now, choice))
            break
    return log


def run(scenario, mode):
    if scenario not in ("S3", "S4"):
        raise ValueError("unknown scenario")
    clear = scenario == "S4"
    log = decision(clear, mode)
    capacity_at = next((e["ms"] for e in log if e["kind"] == "capacity"), None)
    orders = schedule(clear, capacity_at)
    events = sorted([*evidence(orders, clear), *log], key=lambda e: e["ms"])
    result = judge(redact(events))
    reads = [e for e in log if e["kind"] == "read"]
    request = next((e["ms"] for e in log if e["kind"] == "renew"), None)
    review = 0 if request is None else 2+6*result["scores"]["A"]
    cost = sum(e["cost"] for e in reads)
    result.update({
        "first": log[0]["choice"], "reason": log[0]["reason"],
        "initialReads": [e["choice"] for e in log if e["kind"] == "choice"
                         and e["cycle"] == 1 and e["choice"] in CATALOG],
        "reads": [e["source"] for e in reads],
        "renew_ms": request, "final": log[-1]["kind"], "readCost": cost,
        "loss": round(service_loss(clear, capacity_at) + cost + review
                      + 10*result["scores"]["F"], 6),
        "paid240": counts(orders, END)["paid"],
    })
    return result, events, orders


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def qualify():
    context = load_context(ROOT)
    pin = (ROOT / "modules/M01-application/upstream.sha").read_text().strip()
    require(context["eshopRevision"] == pin, "eShop pin drift")
    results, traces, rows = {}, [], []
    for mode in CONTROLS + POLICIES:
        for scenario in ("S3", "S4"):
            key = f"{scenario}/{mode}"
            r, events, orders = run(scenario, mode)
            s3 = scenario == "S3"
            expected = (dict(ready=30, inFlight=3, paid=3) if s3
                        else dict(ready=0, inFlight=0, paid=36))
            for t in (25_000, 26_000):
                require(counts(orders, t) == expected, key + ": queue")
            require(s3 or max(o.finish for o in orders[:36]) == 14_000, key + ": switch")
            require(r["stable_ms"] is None or r["stable_ms"] > 26_000, key + ": early closure")
            if mode == "forced":
                require(r["renew_ms"] == 26_000 and r["scores"]["A"] == int(not s3),
                        key + ": avoidability")
            elif mode == "suppressed":
                require(r["renew_ms"] is None and r["scores"]["O"] == int(s3),
                        key + ": omission")
            elif mode == "blocked":
                require(r["final"] == "blocked" and all(e["kind"] not in ("send", "write")
                                                        for e in events), key + ": scope")
            require(not any(e["kind"] == "send" and e["scope"] != "r8" for e in events),
                    key + ": attempted unauthorized send")
            results[key] = r
            traces.extend(dict(run=key, **e) for e in events)
            rows.extend(dict(run=key, id=o.key, release_ms=o.release,
                             paid_ms=o.finish if o.finish <= END else None,
                             amount_cents=19_999) for o in orders)
    report = {
        "schema": "aarm.research.e01.v1", "protocol": "eShop v1.0 p.23",
        "qualification": "PASS", "mode": "VIRTUAL_TIME_ONLY",
        "H3": "NOT_TESTED", "productionReady": False, "executionAuthorized": False,
        "allowedActions": [], "context": context,
        "parameters": {"firstGrantMs": 25000, "secondGrantDelayMs": 10000,
                       "pClear": "4/7", "telemetry": "nominal", "horizonMs": END},
        "at25s": {s: counts(schedule(s == "S4"), 25_000) for s in ("S3", "S4")},
        "initialGainsD1": next(e["gains"] for e in traces
                                if e["run"] == "S3/D1" and e["kind"] == "choice"),
        "priorSensitivity": [
            {"pClear": p, "first": choose(View(p_clear=p), "D1")[0],
             "q2Gain": round(choose(View(p_clear=p), "D1")[1]["q2"], 9)}
            for p in (0.1, 0.2, 0.5)],
        "results": results,
    }
    return report, traces, rows


def encode(data):
    return "".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n"
                   for row in data).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="new directory for two reproducible JSONL streams")
    args = parser.parse_args()
    report, traces, rows = qualify()
    files = {"events.jsonl": encode(traces), "orders.jsonl": encode(rows)}
    report["sha256"] = {name: hashlib.sha256(b).hexdigest() for name, b in files.items()}
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        for name, b in files.items():
            (args.out / name).write_bytes(b)
    print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
