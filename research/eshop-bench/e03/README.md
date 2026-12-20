# E03 · When does an extra observation pay off?

[Guide français](README.fr.md) · [Decision model](../README.md) · [Distributed lab](../distributed/README.md) · [Workflow](../../../.github/workflows/research-e03.yml)

Three policies share the E01 observation model, the E02 lab and the same permission gate. D1 values a further observation before deciding. C refreshes invalidated dependencies in catalog order. Ce sorts those dependencies by cost. On this pair, C and Ce start with no invalidated dependencies and therefore have the same behavior. Small differences in wall time between those two arms are not evidence of different rules.

## Paired design

For each policy, S3 keeps a 16 s processing delay. S4 switches to 0.5 s at 8 s, including work in progress. S3-hold repeats S3 and withholds the request after the decision. This last trial estimates the no-action trajectory. A forced hold is not a spontaneous policy omission.

The policy has no scenario input. An optional q₂ probe completes at 26 s. Without the probe, the policy can request renewal immediately at 25 s. An independent audit records the same handler measurement in every arm. Simulated approvals arrive after 10 s. The common E01 continuation verifies q₅ for r8 before allowing two extra local workers. An r7 grant alone cannot be reused.

## Reproduce

On a disposable Linux host with the [E02 prerequisites](../distributed/README.md), from the repository root, run the following. GitHub Actions uses nine separate hosts. The local equivalent runs sequentially with a new database, broker and service processes each time.

```bash
set -euo pipefail
(cd research/eshop-bench/e03 && python3 -m unittest -v)
work=$(mktemp -d)
export GITHUB_RUN_ID="local-$(basename "$work")"
for mode in S3 S4 S3-hold; do
  for policy in D1 C Ce; do
    bash research/eshop-bench/distributed/run.sh "$mode" "$work/e03-$mode-$policy" "$policy"
  done
done
python3 research/eshop-bench/e03/compare.py "$work"/e03-*/evidence.json > "$work/comparison.json"
python3 research/eshop-bench/e03/summary.py "$work/comparison.json"
```

For an offline check, extract each of the nine `e03-*` artifacts into its own directory and run the last two commands. Keep `images.txt`, `changes.diff` and `sdk.txt` beside each `evidence.json`. The comparator checks provenance and reruns the policy-blind E02 assessment. Artifacts expire after 14 days. Rerun the whole block after a technical failure, preserving the failed run separately.

## Read the comparison

`decision_ms` measures the time of the decision from the start. `compute_ns` covers first-cycle calculations only, excluding any q₂ wait. `continuation_ns` separately times the common second cycle. `read_cost` adds the actual E01 query prices. `extra_worker_ms` integrates the two extra consumers from observed attachment to 240 s. These are resource indicators, not monetary bills.

`contrasts` reports D1 minus each comparator by scenario. `hold_minus_scale_ms` is the last initial SQL payment time in S3-hold minus that in S3. Avoidable requests and scale-outs are counted when the S4 workload has already recovered. A missing stability time stays null. Six witnesses must each reach Paid in PostgreSQL within 60 s and all 42 orders require 30 s of corroborated stability by 240 s. The UI, real human approvals and live payments are outside this experiment.

The nine cells are matched by schedule, not by host. One block is descriptive. Its 378 orders are dependent within episodes. No confidence interval, p-value or test of H3 follows from it.
