# M05.1 — AACS autonomy contract

Planete IT · Michel Hubert · [French lab guide](README.fr.md) · [Journal](journal.md)

A declaration-only, synthetic teaching profile. The agent proposes, an independent gateway will authorize, and a separate executor will act. A syntactically and semantically valid contract is not an authorization.

[Contract fixture](contract.synthetic.json) declares an exact synthetic issuer/subject, distinct approvers, a resource-operation pair (not a cross-product), UTC validity, bounded operation count/duration/estimated EUR minor-unit cost, mandatory independent evidence, human approval, single-use request ID, post-action verification, and stop/escalate failure handling. A restart is not reversible; no technical rollback is asserted. Empty grants are valid and deny by default.

Run `python3 -m unittest -v` and `python3 contract.py` from this directory. The [inspection](inspection.synthetic.json) reproduces and always returns DENY, no allowed actions, and executionAuthorized=false. 31 local tests; standard-library Python 3.10+. No real identity verification, trusted policy load, clock evaluation, approval authentication, budget reservation, replay state or execution. The digest binds content but does not authenticate it.

M05.2 will introduce an offline evaluation engine. M05.3/4 will address identity, scope, approvals, budget and replay resistance, M05.5 acceptance; M06 is the governed executor. No cloud requests or resources; costs are limited to local/runner computation. Delete temporary outputs and copies, retain versioned fixtures. Existing pilot cost and cleanup remain unresolved.
