# Azure deployment / Déploiement Azure

Pinned candidate: dotnet/eShop f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd. Upstream README documents Aspire deploy; global.json requires .NET 11.0.100. This is a pinned main revision, not a verified stable release. Validate SDK and Aspire CLI availability and local tests before enabling deployment.

Create a dedicated resource group rg-aarm-contoso-dev in francecentral, tagged aarm=contoso-dev. Register required resource providers with an administrator. Configure GitHub environment contoso-dev, restrict deployment to main, and require reviewers where supported. Create an Entra application/service principal with federated credential subject repo:hubertmichel/agentic-application-reference-model:environment:contoso-dev, audience api://AzureADTokenExchange, issuer https://token.actions.githubusercontent.com. Grant only necessary rights on the dedicated group; Contributor may be insufficient for role assignments, which must be reviewed separately. No subscription-wide Owner grant.

Environment variables: AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID, ASPIRE_CLI_VERSION (reviewed exact version), STOREFRONT_URL (verified HTTPS storefront endpoint; first run may need endpoint discovery then rerun smoke test). Review Azure Pricing Calculator for compute, registry, storage, logs and network before entering DEPLOY. No fixed estimate yet. Demo data only. Review upstream license.

Manual cleanup: verify subscription, resource group name, tag and contents, then run az group delete --name rg-aarm-contoso-dev interactively. This removes ALL resources in the group. Verify deletion and residual charges. Never reuse this group for other workloads.

FR : créer le groupe dédié et son tag, configurer la fédération OIDC et les variables ci-dessus, valider le coût et les versions, puis déclencher manuellement le workflow depuis main. Le premier déploiement peut nécessiter la récupération de l'URL du storefront avant le test HTTP. Nettoyage manuel après contrôle du contenu du groupe. Aucun déploiement ni test Azure réalisé à ce stade.
