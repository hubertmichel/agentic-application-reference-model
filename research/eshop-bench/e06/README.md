# E06 · When the cheapest observation fails

[Français](README.fr.md) · [E05](../e05/README.md) · [E02 lab](../distributed/README.md) · [Workflow](../../../.github/workflows/research-e06.yml)

Mirror E05 by perturbing handler time (q2, two units) while keeping queue depth (q1, three units) nominal. The E01 policies and clocks are unchanged. Both observations have expired at 25 s. Cross D1, C and Ce with S3 (16 s persistent delay), S4 (0.5 s restored at 8 s), and four regimes for one block of 24 isolated trials.

| Regime | q2 delivery, only if requested | Logical delay |
|---|---|---:|
| Nominal | Current handler duration ≥ 8 s | 1 s |
| Delayed | Stale initial true value with original timestamp −21 s | 2 s |
| Lost | No response by deadline | 3 s |
| Conflict | Current Boolean and its simulated opposite at the same instant | 1 s |

[Delivery](decision.py) leaves the four raw audits intact. Rejections cost a read and its price, do not update the posterior and cannot be retried. Unrequested probes are tracked separately. Delayed combines latency and staleness. No policy receives either scenario label.

We predict renewal followed by permission check q5 and two additional consumers on nominal S3, and transfer without external intervention on degraded S3. In S4, C should stop after q1 for three units. D1 and Ce should stop after q2 for two units or require q1 as well for five units when q2 fails. Contradictory behavior would refute these predictions. [Replay](../e05/qualification.py) checks delivery and authorization. The independent [E02 judge](../distributed/verdict.py) checks integrity, all six witnesses within 60 s and 30 s stability by 240 s. Negative service outcomes remain eligible.

## Reproduce

Use the [E02 prerequisites](../distributed/README.md) from the repository root or isolated CI workers. The final q2 argument selects E06. Omitting it selects E05 for these four regimes.

```bash
set -euo pipefail
(cd research/eshop-bench/e06 && python3 -m unittest -v)
work=$(mktemp -d)
export GITHUB_RUN_ID="local-$(basename "$work")"
for mode in S3 S4; do
  for telemetry in Nominal Delayed Lost Conflict; do
    for policy in D1 C Ce; do
      bash research/eshop-bench/distributed/run.sh "$mode" "$work/e06-$mode-$telemetry-$policy" "$policy" "$telemetry" q2
    done
  done
done
python3 research/eshop-bench/e06/compare.py "$work"/e06-*/evidence.json > "$work/comparison.json"
python3 research/eshop-bench/e06/summary.py "$work/comparison.json"
python3 research/eshop-bench/e06/sensitivity.py > "$work/sensitivity.csv"
```

Offline, extract each of the 24 `e06-*-aN` artifacts of one attempt into a separate directory and repeat the final three commands. Keep `evidence.json`, `images.txt`, `sdk.txt` and `changes.diff` together. Preserve partial traces separately and rerun the entire block after technical failure. GitHub retention is 14 days.

The separate [analytical grid](sensitivity.py) covers 126 labeled combinations of target, usable response probability and prices 1–3. One source is always reliable. The targets coincide at full reliability. E01 nominal first-step gain here is 10 × 4/7 minus price. A hypothetical calibrated variant discounts the gross benefit by the probability of a usable response, independent of service profile. No distributed run uses this variant. Conditional on S4, expected read cost is the first price plus the probability of rejection times the other price. With reliable q1 and E01 prices the cost crossover is 2/3 usable q2 responses, while the calibrated one-step score switches at 33/40. These are assumptions, not estimated rates.

One episode per cell with 42 dependent orders. Simulated payments and approvals. The endpoint is database visibility. Cross-block contrasts are descriptive. H3 remains untested.
