# M01 — Evidence and release gates

Do not mark an item complete from a successful infrastructure creation alone.

| Gate | Expected evidence | Status on 19 December 2026 |
|---|---|---|
| G0 — Pin | `git rev-parse HEAD`, LICENSE MIT, SDK/config | Passed — pinned checkout and CI |
| G1 — Local server | .NET build + upstream server tests exit 0 | Passed — 127/127 upstream server tests |
| G2 — Local business journey | Playwright catalog, session, basket, checkout; new order in history; no unexpected/flaky/skipped results | Passed — 4/4 Playwright journeys |
| G3 — Azure go/no-go | G1/G2 pass, dedicated resource group in authorized subscription, West Europe quotas, resource list/SKUs, worst-case cost estimate, €20 limit, expiry and cleanup owner | Partial — OIDC and empty group verified; regional environment quota 1/20; remaining checks pending |
| G4 — Azure runtime | App endpoints and identity, resource health, synthetic catalog and checkout result, private/protected dashboard | Partial — 13/13 revisions ready, 7/7 application checks and 4/4 automated cloud journeys passed, including synthetic checkout and order history; Aspire Dashboard not active, protected dashboard and telemetry pending. See [M01.3 evidence](functional-acceptance.fr.md). |
| G5 — Cleanup | Verified dedicated resource group deleted, no residual billable resources; review delayed charges | Pending |

G0–G2 qualify local baseline. G3 is mandatory before any paid resource creation. G4–G5 qualify the cloud trial before M02. A successful fictional checkout is not evidence of payment settlement or production readiness.

## Public evidence template
- Run URL / AARM commit / upstream pin:
- UTC date / SDK / Aspire version if used / Docker version / Node:
- Server build and tests (exit status):
- Catalog, login, cart, checkout (result):
- Cloud environment: not attempted / attempted / verified / cleaned:
- Resource categories, anonymized identifiers, region, estimated and final charges:
- Actual G0–G5 checklist, exceptions, owner and follow-up:

Store no credentials, dashboard token, cookies, traces, real customer data or subscription identifiers in public evidence.
