# AACS — draft v0.1

Autonomy contracts describe identity, resource scope, allowed operations, limits, validity, verification and rollback. Default deny. Unknown or missing evidence must block execution. Approval cannot override identity or resource boundaries.

## M05.1 declarative teaching profile

The reference implementation is [M05.1](../../modules/M05-autonomy-gateway/README.md). The [synthetic example](../../modules/M05-autonomy-gateway/contract.synthetic.json) defines the v0.1 JSON shape, enforced by the [declaration validator](../../modules/M05-autonomy-gateway/contract.py). It is deliberately **DRAFT_OFFLINE** and synthetic only.

- Contract identifier and revision identify a policy declaration, not a signed credential. Unknown fields and duplicate JSON keys are rejected.
- Exact issuer/subject identities and separate approvers are declarations only, not authenticated principals.
- Grants bind exact resource and operation pairs; no wildcard matching or resource/operation cross-product.
- UTC validity is half-open; declaration validation checks interval shape and duration only, not current time.
- Limits are cumulative operation count and estimated cost in integer EUR minor units, plus maximum duration per operation. Actual cost is not guaranteed by an estimate.
- Human approval and independent evidence required for each declared grant; a grant is not permission. Single-use request identifiers require future trusted atomic replay prevention.
- Verification and failure handling are mandatory. The synthetic restart has no reversible rollback; stop and escalate on degradation.

The v0.1 inspection always returns DENY, executionAuthorized=false and allowedActions=[] even for a valid contract. No production authorization or identity attestation is implemented. M05.2 will evaluate requests offline; M05.3/4 will design independent verification and enforcement interfaces; M06 is the governed executor.
