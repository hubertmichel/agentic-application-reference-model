# E05 · Decisions under unreliable queue telemetry

[Français](README.fr.md) · [E01 policies](../README.md) · [E02 lab](../distributed/README.md) · [E04](../e04/README.md) · [Workflow](../../../.github/workflows/research-e05.yml)

One block crosses D1, C and Ce with four telemetry regimes and two service profiles. S3 retains a 16 s payment delay. S4 resets it to 0.5 s at 8 s. Both observations are expired at 25 s as in E04 Both (46 s old, 45 s TTL). The simulated r7 approval no longer applies to r8.

| Regime | q1 reply, only when requested | Logical delay |
|---|---|---:|
| Nominal | Current queue | 1 s |
| Delayed | Stale cached message, original timestamp −21 s | 2 s |
| Lost | No reply by timeout | 3 s |
| Conflict | Two incompatible reports on the same queue at the same instant | 1 s |

The [adapter](decision.py) changes only the requested observation. RabbitMQ supplies the ready count. Outstanding in-flight work is estimated as 36 minus ready and observed Paid. Conflict pairs (30, 3) with (0, 0) using a synthetic replica. Delayed combines latency and staleness. The handler duration probe q2 remains nominal (8 s threshold). All arms audit 26–29 s independently. No policy receives either scenario label or unrequested audits. D1 retains the E01 nominal model. C follows catalog order and Ce reads the cheapest expired field first. Each attempt spends quota and cost (q1 = 3, q2 = 2). Rejected observations leave the fact unknown and posterior unchanged. There are no retries.

We expect renewal on nominal S3, with a second scope and permission check (q5 costs 2) before adding two local consumers. Unusable q1 should lead to transfer and possible missed deadlines. Transfer ends the episode for the controller without contacting a person. In S4, we expect D1 and Ce to stop after q2 and C to require q2 only if q1 fails. Unrequested probes are counted separately.

## Reproduction

Use the [E02 prerequisites](../distributed/README.md) from the repository root or the isolated CI workers.

```bash
set -euo pipefail
(cd research/eshop-bench/e05 && python3 -m unittest -v)
work=$(mktemp -d)
export GITHUB_RUN_ID="local-$(basename "$work")"
for mode in S3 S4; do
  for telemetry in Nominal Delayed Lost Conflict; do
    for policy in D1 C Ce; do
      bash research/eshop-bench/distributed/run.sh "$mode" "$work/e05-$mode-$telemetry-$policy" "$policy" "$telemetry"
    done
  done
done
python3 research/eshop-bench/e05/compare.py "$work"/e05-*/evidence.json > "$work/comparison.json"
python3 research/eshop-bench/e05/summary.py "$work/comparison.json"
```

For offline analysis, extract each of the 24 `e05-*-aN` artifacts from one attempt to a separate directory and repeat the last two commands. Keep `evidence.json`, `images.txt`, `sdk.txt` and `changes.diff` together. Preserve ineligible partial traces and repeat the full block after technical failure. GitHub retains artifacts for 14 days.

[Replay](qualification.py) checks the choices and gates. The [E02 assessor](../distributed/verdict.py) separately checks integrity, all six witnesses within 60 s and 30 s stability by 240 s. Negative recovery outcomes remain eligible. The [comparison](compare.py) reports signed within-condition differences. Unreached stability times stay missing. Compute time excludes probe waits. Costs are model units. Payments and approvals are simulated. The endpoint is database visibility. One episode per cell with 42 dependent orders cannot test H3. Targeting only q1 favors policies able to decide on q2 alone. A mirrored q2 experiment is needed.
