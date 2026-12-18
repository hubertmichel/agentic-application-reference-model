# M01 — Journal de déploiement Contoso Commerce

Date initiale : 2026-12-18. Maintenir ce journal à chaque étape, avec date, résultat, preuve et décision. Ne jamais y inscrire de secrets.

| Étape | Action | Statut | Preuve attendue |
|---|---|---|---|
| 01 | Initialiser M00 | Fusionné | PR #1 |
| 02 | Préparer M01 et pipeline | Publié sur branche | PR #2 |
| 03 | Revue Copilot et CI, fusion PR #2 | À vérifier | URL PR et runs |
| 04 | Valider révision eShop f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd, licence, SDK .NET 11 et version Aspire CLI | À faire | Versions et résultats |
| 05 | Exécuter eShop localement avec Docker et Aspire | À faire | Smoke test et captures sans secrets |
| 06 | Examiner plan Azure, quotas France Central, fournisseurs et coûts | À faire | Estimation approuvée |
| 07 | Créer groupe dédié rg-aarm-contoso-dev, tag aarm=contoso-dev | À faire | ID du groupe |
| 08 | Créer identité Entra, fédération OIDC et RBAC minimal | À faire | Configuration vérifiée |
| 09 | Configurer environnement GitHub contoso-dev et variables | À faire | Contrôles et variables non secrètes |
| 10 | Valider pipeline, déclencher manuellement DEPLOY depuis main | À faire | Run GitHub Actions |
| 11 | Identifier URL storefront et configurer STOREFRONT_URL | À faire | URL vérifiée |
| 12 | Valider HTTP, parcours métier et santé des services | À faire | Résultats de tests |
| 13 | Documenter coûts réels et procédure de nettoyage, tester nettoyage dans environnement dédié si approprié | À faire | Inventaire et preuves |
| 14 | Valider M01 avant M02 | À faire | Décision et preuves |

## Références
- [Guide Azure](azure-deployment.md)
- [Critères d’acceptation](acceptance.md)
- [PR #2](https://github.com/hubertmichel/agentic-application-reference-model/pull/2)

## Journal des décisions
- 2026-12-18 : privilégier eShop et Aspire natifs, OIDC, déploiement manuel et environnement DEV isolé. Aucun déploiement Azure confirmé. Révision candidate non validée comme release stable. Workflow de nettoyage automatisé et estimation chiffrée restent à produire.

## Modèle de compte rendu
Date / étape / commande ou action / résultat / preuve / difficulté / correction / prochaine action.
