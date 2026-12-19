# M01 — Deploy Contoso Commerce

[Guide français](README.fr.md)

This module establishes a repeatable application and business journey before M02, without rewriting eShop. It reuses the [reviewed upstream revision](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd) (MIT), pinned in `upstream.sha`. The current upstream requires .NET SDK 11.0.100 or a compatible later .NET 11 feature band, Aspire SDK 17, a compatible Aspire CLI, Docker/OCI, Git and Node LTS for Playwright. Foundry is disabled.

## Local first

```bash
bash modules/M01-application/bootstrap.sh
cd .work/eshop
dotnet --version
aspire --version
docker info
export UseFoundry=false
aspire run
```

Open the token-protected, local Aspire dashboard and Online Store. Never expose the dashboard or publish its token. Stop with Ctrl+C; use an isolated checkout and container runtime.

After stopping AppHost, run the upstream server and browser suites (Playwright starts AppHost):
```bash
dotnet build eShop.Web.slnf
dotnet test --solution eShop.Web.slnf --no-build --no-progress --output detailed
npm ci
npx playwright install --with-deps chromium
# Set the public seeded test account from upstream .github/workflows/playwright.yml,
# never a real credential.
export ESHOP_USE_HTTP_ENDPOINTS=1 UseFoundry=false
npm run test:e2e
```

The AARM local workflow runs these independently on ephemeral GitHub-hosted runners and reports sanitized outcomes. Pinned application code does not pin every image/runtime dependency; record observed versions. Checkout tests validate a fictional order, not actual payment.

## Azure after local acceptance

The upstream AppHost already defines an Azure Container Apps environment. Use native Aspire CLI (not the older azd path): [documented deployment](https://aspire.dev/deployment/azure/container-apps/). The detailed [French runbook](azure-runbook.fr.md) establishes West Europe, a user-approved €20 ceiling, a short dedicated sandbox, resource plan/cost review before any deployment, and verified cleanup. Budgets alert but do not hard-stop consumption. Local tests, offline previews and public tariff queries use no Azure credentials. The separate manually triggered OIDC preflight uses Reader only on the dedicated M01 group, with protected environment approval; no provisioning in CI. See the [existing-foundations candidate](azure-lab/deployment-candidate.fr.md). PostgreSQL, Redis and RabbitMQ containers are evaluation-only.

[Acceptance](acceptance.md) · [Architecture](architecture.mmd) · [Journal](journal.md).

Status: local baseline and read-only preflight verified; cloud deployment remains blocked by G3. See the [cloud gate](cloud-gate.fr.md).
