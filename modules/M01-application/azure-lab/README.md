# AARM M01 — bounded Azure lab profile

Explicit, opt-in AppHost deployment-only overlay for the pinned MIT eShop revision. No change to business services. Native Aspire `PublishAsAzureContainerApp` callbacks set min and max to 1 and allocate 0.5 vCPU / 1 GiB for 11 apps, 1 vCPU / 2 GiB for PostgreSQL and RabbitMQ. This is a sizing candidate for a short demonstration, not production capacity or a proven runtime. Three external ingress modules remain as in upstream.

- Run `bash modules/M01-application/bootstrap.sh` to clone the reviewed eShop SHA.
- Run `bash modules/M01-application/azure-lab/apply.sh` from the AARM root. The script checks pin and clean tree; it refuses a second application.
- For the offline preview only, set `AarmM01Lab=true`, `UseFoundry=false`, and run the pinned Aspire 17 CLI publish. The preview workflow applies the patch, compiles Bicep and enforces the exact app/replica/sizing/ingress profile.
- Never deploy the original uncapped AppHost or a preview whose profile validation fails. A single replica and the indicated sizing do not guarantee runtime success. Azure charges can continue across deployment/revisions and cleanup. Cost estimate, quotas, gated authorization and verified cleanup remain mandatory.
- Local baseline workflow continues to use the unchanged pinned upstream.
