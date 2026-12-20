# E02 · An empty queue can hide a stalled order

[Guide français](README.fr.md) · [E01](../README.md) · [GitHub Actions](../../../.github/workflows/research-e02.yml)

When approval arrives after the service revision changes, should the controller request a second approval to add two payment consumers? This is an integration exercise based on the S3/S4 pair on page 23 of the AARM eShop experimental protocol v1.0. It covers the path from stock confirmation to a recorded simulated payment.

## Execution

Use a disposable Linux host with local Docker, Bash, Git, OpenSSL, the .NET 11 SDK and Python 3.12 with venv. Start in the repository root. Allow four minutes of observation per run plus dependency restoration and build time.

```bash
(cd research/eshop-bench/distributed && python3 -m unittest -v)
work=$(mktemp -d)
for mode in S3 S3-hold S4; do
  bash research/eshop-bench/distributed/run.sh "$mode" "$work/$mode" || exit 1
done
echo "$work"
```

Each job builds [M01’s pinned eShop revision](../../../modules/M01-application/upstream.sha) in a new directory, starts RabbitMQ and PostgreSQL on random loopback ports, and runs Ordering.API and three PaymentProcessor processes. Image digests and Python package versions are fixed in the script. The shell trap removes both containers, their volumes and temporary files on exit. Use ephemeral hosts to cover abrupt termination. The script refuses to reuse an output directory. No Azure credentials or external payment provider are involved.

The [instrumentation](instrument.py) limits RabbitMQ prefetch to one, gates the initial deliveries, introduces a controlled wait in the payment handler and removes the sample ten-second delay in Ordering.API. The generated diff applies only to the clean throwaway clone. Orders 1–36 start behind the barrier with three deliveries reserved. Witnesses 37–42 arrive every five seconds from 120 to 145 s. Order 44 must complete before the trial. Order 43 exercises eShop’s exception hook and must remain at `StockConfirmed` even when the ready count reaches zero. Neither control is scored.

## Three separate runners

| Trial | Fault | Expected D₁ response | Intervention |
|---|---|---|---|
| S3 | 16 s per payment | Renew | Two additional workers following a new approval |
| S3-hold | Same as S3 | Renew | Withhold request and keep three workers |
| S4 | Switch at 8 s to a 0.5 s wait, including in-flight work | Abandon | Keep three workers |

The change from r7 to r8 at 8 s, notice at 9 s, stale approval at 25 s and renewed approval after ten seconds are scripted. [D₁](../policies.py) uses the E01 observation model, its historical M03/M04 context and a measured q₂ handler sample at 26 s. It classifies samples of at least 8 s as slow. Only the harness sees the scenario name and the 25/26 s queue samples. The second check must confirm permission for r8 during [37, 39) seconds. The actual broker attachment time is recorded.

[Qualification](qualification.py) checks that the injection took effect and that the expected branch ran. [Assessment](verdict.py) operates on 42 order records without the scenario label. Each must have exactly one measured delivery, one StockConfirmed-to-Paid transition, one payment success, one Paid notification, one published outbox record, the expected 19,999 cents and no regression. Two audit queues and a read-only SQL view provide these observations.

The observer polls approximately every 200 ms. Each witness must become visible in PostgreSQL within 60 s of release. Stability begins once all 42 observations are corroborated by the message audit and outbox. The 30 s interval must end by 240 s. A late trial may preserve integrity while failing recovery. A complete workflow can therefore include a failed recovery.

## Recheck the results

The `e02-<mode>` artifacts retain `evidence.json`, `images.txt`, `sdk.txt` and `changes.diff` for 14 days. The local equivalent is below. For downloads, substitute the three extracted evidence file paths from one run. Verify that the GitHub run, SDK, diff and image digests match before comparing.

```bash
python3 research/eshop-bench/distributed/compare.py "$work"/{S3,S3-hold,S4}/evidence.json
```

`hold_minus_scale_ms` is the last observed initial SQL payment time with three workers minus the corresponding time with five. It describes these runs only. This bench does not measure customer UI visibility, real approvals, a provider charge or inter-host network failures. It does not validate the nine-message threshold or test H3 against C and Cₑ. Witnesses in the same queue are dependent.
