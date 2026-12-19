# M01 — Connecter GitHub à Azure par OIDC, en lecture seule

But : vérifier l'accès à un groupe dédié en West Europe **avant toute opération facturable**. Ce workflow ne dispose d'aucune commande de déploiement. Aucun mot de passe, secret client, certificat ou jeton ne doit être transmis par chat ou commité.

## 1. Choisir le périmètre Azure

Dans [Azure Portal](https://portal.azure.com/), sélectionner l'abonnement explicitement autorisé. Pour ce pilote, Microsoft Azure Sponsorship héberge aussi d'autres projets : seul le groupe dédié est accessible à l'identité de préflight. Un mainteneur autorisé crée/vérifie un groupe **vide**, exclusif au M01, nommé `rg-aarm-m01-weu-<suffixe alphanumérique minuscule de 4–20 caractères>` dans West Europe. La création du groupe seul ne crée pas de service de calcul. Ne pas utiliser un groupe existant partagé. Ne pas créer de service Cloud Shell ou de stockage supplémentaire simplement pour suivre le guide.

## 2. Créer une identité Entra de préflight

Dans Microsoft Entra ID > App registrations > New registration, créer une application mono-tenant dédiée `aarm-m01-preview`, sans URI de redirection ni secret client. Dans Certificates & secrets > Federated credentials, ajouter le scénario GitHub Actions deploying Azure resources.

| Champ | Valeur |
|---|---|
| Organisation | hubertmichel |
| Repository | agentic-application-reference-model |
| Entity type | Environment |
| Environment | aarm-m01-azure-preflight |
| Issuer | https://token.actions.githubusercontent.com |
| Audience | api://AzureADTokenExchange |
| Sujet GitHub immuable vérifié | `repo:hubertmichel@27852275/agentic-application-reference-model@1502451908:environment:aarm-m01-azure-preflight` |

Ce dépôt utilise le sujet immuable avec IDs GitHub (référentiels créés après le 15 juillet 2026). Dans Entra, utiliser le scénario « Other issuer » si le modèle GitHub ne génère que le format historique ; vérifier issuer, audience et subject exacts. Ne jamais imprimer le JWT ni contourner la fédération. Voir [GitHub — immutable subject claims](https://docs.github.com/en/actions/reference/security/oidc#immutable-subject-claims). Aucun secret client. Créer l'identité de service associée si nécessaire. Sur le groupe de ressources dédié seulement : IAM > Add role assignment > **Reader**, application/identité `aarm-m01-preview`. Ne pas donner Owner, Contributor ou un rôle de souscription à cette identité. Si un groupe vide ne peut pas être créé ou identifié, arrêter.

## 3. Protéger l'environnement GitHub

Dans [Settings > Environments](https://github.com/hubertmichel/agentic-application-reference-model/settings/environments), créer `aarm-m01-azure-preflight`. Autoriser la branche `main` uniquement (deployment branches & tags : selected branches). Exiger une revue humaine par le propriétaire et désactiver le contournement administrateur. Dans ce laboratoire, un seul relecteur (`hubertmichel`) est configuré ; l'option d'interdiction d'auto-revue n'est pas activée. Le propriétaire approuve manuellement le workflow et l'identité reste en lecture seule.

Configurer **au niveau de l'environnement**, pas au niveau du dépôt :
- Secret `AZURE_CLIENT_ID` : Application (client) ID.
- Secret `AZURE_TENANT_ID` : Directory (tenant) ID.
- Secret `AZURE_SUBSCRIPTION_ID` : ID de la souscription de laboratoire.
- Variable `AARM_RESOURCE_GROUP` : nom exact du groupe vide et dédié.

Ce sont des identifiants, pas des secrets d'authentification permanents. Utiliser néanmoins les secrets GitHub pour ne pas les rendre publics. Ne rien coller dans le chat.

## 4. Lancer le test

Après fusion de la PR et protections vérifiées, GitHub Actions > M01 Azure OIDC preflight (read only) > Run workflow > main. Valider l'environnement si requis. Le job ne fait que l'authentification OIDC, la comparaison de la souscription (sans affichage), la vérification de la région du groupe et de sa vacuité. Il ne valide ni les quotas ni le coût, ni les permissions de déploiement.

## 5. Déploiement distinct, à autoriser ultérieurement

Prévoir un environnement et une identité séparés pour le déploiement, avec approbation manuelle et périmètre minimal. Les artefacts du preview comprennent un module de création de groupe et une attribution de rôle ; Contributor sur le groupe seul ne suffit pas à autoriser les attributions RBAC, et un déploiement au scope souscription peut être bloqué. Adapter/revoir le chemin de provisioning et préparer les rôles nécessaires précisément, avec l'administrateur Azure. Ne jamais augmenter au rôle Owner ou Contributor au niveau de la souscription pour contourner un refus. Le préflight Reader ne sera pas promu. Vérifier également tarifs, quotas, groupe, expiration et procédure de nettoyage.

Ressources : [Microsoft Learn — Azure login with OIDC](https://learn.microsoft.com/azure/developer/github/connect-from-azure-openid-connect), [Entra — Workload identity federation](https://learn.microsoft.com/entra/workload-id/workload-identity-federation-create-trust), [GitHub — Environments](https://docs.github.com/actions/deployment/targeting-different-environments/managing-environments-for-deployment).

## 6. Preuve du 19 décembre 2026

[Run #1 — 50458791976](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50458791976), `main` au commit `d8a09cb`, **success** : toutes les étapes (configuration exacte, OIDC, vérification de l’abonnement et du groupe vide de West Europe) ont réussi. L'identité Reader n'a été ni promue ni réutilisée pour un déploiement. Aucun service applicatif créé.
