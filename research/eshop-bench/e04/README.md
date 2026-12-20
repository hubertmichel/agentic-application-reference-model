# E04 · Does probe ordering change the cost of a correct decision?

[Guide français](README.fr.md) · [E02 lab](../distributed/README.md) · [E03](../e03/README.md) · [Workflow](../../../.github/workflows/research-e04.yml)

A block crosses S3 (persistent delay) and S4 (recovery after 8 s) with D1, C and Ce and four freshness configurations. The initial values are fixed. At 25 s an observation timestamped 0 is valid, while a synthetic historical observation timestamped −21 s has exceeded its 45 s inclusive lifetime. Fresh expires neither fact, Q1 expires queue depth, Q2 expires handler slowdown, Both expires both.

The E01 controller sees only requested answers at 26 and possibly 27 s. q1 costs three units and uses RabbitMQ ready depth plus an estimate of outstanding work from 36 minus paid and ready orders. This estimate can include downstream work in transit. q2 costs two units and tests a measured handler duration against 8 s. The common q5 check after renewal costs two units. Audit-only observations cost the controller nothing. Prices are model parameters.

With both facts expired, we predict that C starts with q1, while Ce and D1 start with q2. In S4 one observation should suffice, saving one unit for Ce and D1. In S3 both probes should be needed. The recorder saves actual reads, costs, decision times, simulated grants, capacity changes and 42 orders per trial. [Qualification](qualification.py) replays the algorithm separately from the policy-blind E02 outcome assessment.

## Reproduce from the repository root

Use the [E02 prerequisites](../distributed/README.md). Local runs are sequential. GitHub Actions uses isolated runners.

```bash
set -euo pipefail
(cd research/eshop-bench/e04 && python3 -m unittest -v)
work=$(mktemp -d)
export GITHUB_RUN_ID="local-$(basename "$work")"
for mode in S3 S4; do
  for age in Fresh Q1 Q2 Both; do
    for policy in D1 C Ce; do
      bash research/eshop-bench/distributed/run.sh "$mode" "$work/e04-$mode-$age-$policy" "$policy" "$age"
    done
  done
done
python3 research/eshop-bench/e04/compare.py "$work"/e04-*/evidence.json > "$work/comparison.json"
python3 research/eshop-bench/e04/summary.py "$work/comparison.json"
```

For offline verification, extract all 24 `e04-*-aN` artifacts from the same attempt N to separate folders and repeat the final two commands. The comparison is stored as `comparison-aN`. The actual permission check is recorded in `plan.q5_ms`. On failure the recorder makes a best-effort `partial-audit.json` snapshot that is ineligible for comparison. Keep all four files including the instrumentation diff. The comparison rejects missing, duplicate or mixed trials. Rerun the whole block after a technical failure, preserving the original evidence. Artifacts expire after 14 days.

Contrasts are signed differences within each mode and freshness condition. First-cycle cost excludes q5. Computation excludes waiting for probes. One trial per cell and dependent orders allow a descriptive comparison only. Payments and approvals are simulated. The bench observes SQL and AMQP, without testing UI visibility or H3.
