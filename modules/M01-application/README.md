# M01 — Deploy the Application

[Guide français](README.fr.md)

Reuse upstream .NET eShop rather than fork its application code. This module targets a local baseline first, then an isolated Azure sandbox using the upstream deployment path if supported by the selected revision.

## Prerequisites
Git, Docker, the .NET SDK required by upstream global.json, Azure CLI and azd for cloud deployment. Use a dedicated non-production subscription/resource group.

## Local baseline
Run `bash modules/M01-application/bootstrap.sh <reviewed-commit-sha>`. Follow the upstream README to launch its AppHost. Record the commit, SDK, container runtime, dashboard URL and storefront smoke-test result. Never expose the local Aspire dashboard publicly.

## Azure gate
Inspect the pinned upstream azure.yaml and infrastructure. If absent or incompatible, stop and prepare a reviewed deployment adaptation. If present and supported, from the checkout run `azd auth login`, `azd env new aarm-m01`, `azd provision --preview` if supported by your azd version, then review the resource plan, region, quotas and costs before `azd up`. Do not deploy production data. Record resource IDs and endpoints, verify storefront and service health. Use `azd down` in the dedicated environment after testing and verify no residual billable resources.

## Acceptance
Pinned upstream revision; successful local storefront; documented cloud plan; successful cloud smoke test and cleanup before declaring Azure readiness. No agents or write permissions. Current status: scaffold only, not deployed.
