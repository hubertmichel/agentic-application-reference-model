# M04.0–M04.1 — Evidence-bound diagnosis

Planete IT · Michel Hubert · [French lab guide](README.fr.md) · [Journal](journal.md)

M04 is Diagnosis in the AARM roadmap. M05 will introduce the autonomy gateway; M06 will address governed remediation. This offline increment separates stated alert facts from the SRE Agent's reported Azure Monitor summaries and tests competing hypotheses. It is not a causal inference engine or an executor.

Inputs: [M03 incident packet](../M03-awareness/incident.payment.json), preserving the simulation label, and [separate reported evidence](evidence.payment.json), bound to the packet digest. Run `python3 diagnosis.py` and `python3 -m unittest -v` in this directory. The [example output](diagnosis.payment.json) is reproducible. Six components and 30 reported minute averages make sustained memory pressure less plausible for two payment processors; event-delivery and persistence delays remain unassessed. Reported summaries are not independently authenticated. The alert instance, customer impact and root cause remain unverified.

Scope, classification, source, time window, duplicate components, types and coverage are checked. Neither a LIVE label nor a high memory value proves impact or causality. No Azure call, account permission, secret, action, or additional resource. No execution authorization, even after review. Costs and cleanup of the existing SRE pilot remain separate. See the French guide for acceptance and future work.

## M04.2 — Distributed timeline

[French workshop and read-only capture protocol](timeline.fr.md). The historical case has no trace export. An independent synthetic fixture models seven spans across four trace aliases, parent edges and messaging links without claiming queue latency or root cause. The private KQL template is disabled by default; no query or pilot was performed.

## M04.3 — Double RCA

[French workshop and NRHI improvement backlog](rca.fr.md) · [Reproducible RCA packet](rca.payment.json). The historical KQL simulation trigger is distinct from an actual technical root cause. Systemic evidence gaps are not confirmed systemic causes. Human approval is preserved; no autonomy gain or execution authorization is asserted.

## M04.4 — Supervised Azure SRE Agent review

[French pilot record](sre.review.fr.md) · [Transcribed response](sre.review.observed.json) · [Offline assessment](sre.assessment.observed.json). One authorized Review/Reader conversation; nine structured-output checks passed. No tool span visible in saved history; no independent session audit, new telemetry or execution authorization. Active usage cost pending.

## M04.5 — Lab acceptance and M05 handoff

[Acceptance guide](acceptance.md) · [Machine-readable report](acceptance.payment.json). Run `python3 acceptance.py` to reproduce the six outputs and evaluate ten integration checks. PASS_WITH_LIMITATIONS permits offline gateway design and tests only; no production readiness or live authorization. Independent evidence, session cost and pilot cleanup remain open.
