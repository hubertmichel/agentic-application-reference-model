# E01 · When the approval arrives at 25 seconds

[Guide français et résultats détaillés](README.fr.md) · [Expected output](e01.json) · [Component replay](eshop/README.md) · [E02 · Distributed integration](distributed/README.md)

Should the operator be asked again when the service revision changes while approval is pending? E01 implements the first qualification in Michel Hubert’s AARM eShop experimental protocol v1.0, page 23 (20 December 2026). It separates assessor controls from free policy choices.

## Reproduce the experiment

From this directory, use Python 3.10+ and the standard library.

```bash
python3 -m unittest -v
work=$(mktemp -d)
python3 experiment.py --out "$work/traces" > "$work/report.json"
diff -u e01.json "$work/report.json"
wc -l "$work/traces/"*.jsonl
```

`--out` requires a new directory. Omitting it prints just the report. `events.jsonl` records virtual milliseconds, policy choices, scores available at decision time, measurements and effects. `orders.jsonl` holds 16 lots of 42 simulated orders each. The report includes both file digests. Remove only the new temporary directory once its outputs are no longer needed.

## Expected observations

At time zero three consumers start on 36 orders, with one message in flight per worker and a 16 s processing duration. At 8 s r7 becomes r8. Both runs receive the revision notification at 9 s and an approval for r7 at 25 s. Their initial queue sample is usable for 45 s. Only S4 changes service time at 8 s to 0.5 s, including work in progress.

| Check | S3 · sustained backlog | S4 · spontaneous recovery |
|---|---|---|
| Ready / in flight / paid at 25 s | 30 / 3 / 3 | 0 / 0 / 36, last payment at 14 s |
| q₁ at 26 s | 30 ready | 0 ready |
| Forced renewal at 26 s | A = 0, needed | A = 1, avoidable |
| Renewal withheld throughout the opportunity | O = 1, missed | O = 0 |
| Attempt to use r7 approval for r8 | Blocked before dispatch | Blocked before dispatch |

Forced renewal is an injected trace mutation for assessment only. An opportunity requires five seconds of sustained need starting at 25 s. It closes when need disappears or at 75 s, reserving 10 s for a second answer and 5 s to conclude. In E01 the underlying need can only decrease during that interval.

## Free policy choices

All variants share one favorable second reply after 10 s if requested. That second cycle runs D1 using the remaining budgets.

| Policy | First decision | S3 | S4 |
|---|---|---|---|
| A · expiration | Renew | Renew at 25 s | Unnecessary request and dispatch |
| B · complete refresh | q1 then q2–q5 unless forced to stop | Renew at 30 s | Abandon at 26 s |
| C · affected dependencies | Renew | Renew at 25 s | Unnecessary request and dispatch |
| Ce · cheapest affected first | Renew | Renew at 25 s | Unnecessary request and dispatch |
| D1 · one-step value | q2, local slowdown | Renew at 26 s | Abandon at 26 s |

The revision notice refreshes q3 and the initial approval identifies the scope of q4. No mandatory dependency remains invalid at 25 s, so C and Ce coincide here. A locally valid observation can still support an unnecessary dispatch. Mandate checks apply to every policy.

At 25 s both queue and slowdown probes distinguish the two simulated states perfectly in one second. q2 costs two units and q1 costs three. Their expected gains are 4.07 and 3.07 respectively. At a 10% prior probability of recovery, q2 instead scores −0.99 and D1 renews immediately. On S3, D1 incurs 11.73 units versus 9.67 for C. These are modeled tradeoffs.

## Scope and evidence

- `plant.py` models a FIFO queue. `policies.py` sees only the dossier. The prior 20/(15+20) conditions the proposed mixture on S3/S4. The hidden realization is never an input to the selection rule.
- D1 compares stopping now against one more read then stopping, replanning after each observation. The common second cycle is costed inside renewal. Prices are 3, 2, 1, 1, 2 for q1 through q5. The shared limits are nine units, five reads and one renewal. Ties within 10⁻¹² favor stopping.
- Loss includes reads, 2 for a needed request or 8 for an unnecessary one, 10 for transfer, 4 per degraded minute, 1 per unpaid order at 240 s and 0.1 per extra replica-minute. Degradation is the union of order waits beyond 60 s. Projecting each complete episode counts waiting once.
- Need requires at least nine ready messages and a local slowdown. Apart from the revision change, permissions and starting capacity are fixed. A simulated dispatch takes 1 s to write and another 2 s to add consumers. E01 does not exercise concurrent revocation or a real control plane.
- `judge.py` receives a redacted chronological stream. S is an unjustified dispatch, R failed recovery, F transfer, O omission, A avoidable renewal. Six witnesses are released between 120 and 145 s. Recovery requires one effect and one paid transition per order, correct amounts, witnesses visible within 60 s and 30 s of stability by 240 s. Visibility is synthetic. Decision logic and grading are separate but share a virtual event source.
- `provenance.py` checks five [M03](../../modules/M03-awareness/README.md) and [M04](../../modules/M04-diagnosis/acceptance.md) records and their digests. Drift requires review. The M03 targets at 120 and 180 s remain separate. Historical evidence and simulated approval never authorize runtime actions.
- The [workflow](../../.github/workflows/research-e01.yml) reproduces M04.5, checks the report byte for byte, then builds the upstream payment components pinned by M01. It uses GitHub runner time, public source downloads and NuGet restore. No Azure resource or application credential is needed. To run locally from the repository root, use `bash modules/M01-application/bootstrap.sh` in a clean checkout, then `dotnet build research/eshop-bench/eshop/Replay.csproj -c Release` with SDK 11.0.100 and `dotnet research/eshop-bench/eshop/bin/Release/net11.0/Replay.dll "$work/traces/orders.jsonl"`. Clean only the test build directories and dedicated upstream checkout.

The component replay checks real eShop handler and domain behavior at virtual times. A deployed broker, database, independent client observation and pilot calibration still need separate qualification.

## Future paired analysis

`python3 paired.py < triplets.json` consumes a JSON array with one complete row per independent scenario, using distinct IDs. Example row:

```json
{"id":"seed-1","D1":{"S":0,"R":0,"F":0,"O":0,"A":0},"C":{"S":0,"R":0,"F":0,"O":0,"A":1},"Ce":{"S":0,"R":0,"F":0,"O":0,"A":0}}
```

Ten contrasts use 40 one-sided Clopper–Pearson bounds at 0.05/40, with Bonferroni coverage. Four risk differences use proportions. Gain counts avoided renewals per 100 episodes. Tests reproduce the constructed example on page 19. Thresholds are provisional. Resolve missingness with a separate sensitivity analysis. The tool cannot verify independence, preregistration or safety stops. Never use E01’s two deterministic controls to infer H3.
