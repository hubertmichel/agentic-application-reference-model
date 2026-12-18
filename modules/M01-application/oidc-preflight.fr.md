# M01 — Connecter GitHub à Azure par OIDC, en lecture seule

But : vérifier l'accès à un groupe dédié en West Europe **avant toute opération facturable**. Ce workflow ne dispose d'aucune commande de déploiement. Aucun mot de passe, secret client, certificat ou jeton ne doit être transmis par chat ou commité.

## 1. Choisir le périmètre Azure

Dans [Azure Portal](https://portal.azure.com/), sélectionner l'abonnement de laboratoire autorisé (hors production). Un mainteneur autorisé crée/vérifie un groupe **vide**, exclusif au M01, nommé `rg-aarm-m01-weu-<suffixe alphanumérique minuscule de 4–20 caractères>` dans West Europe. La création du groupe seul ne crée pas de service de calcul. Ne pas utiliser un groupe existant partagé. Ne pas créer de service Cloud Shell ou de stockage supplémentaire simplement pour suivre le guide.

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
| Sujet GitHub standard | repo:hubertmichel/agentic-application-reference-model:environment:aarm-m01-azure-preflight |

Vérifier le sujet exact affiché (les configurations GitHub personnalisées peuvent modifier la claim sub). Aucun secret client. Créer l'identité de service associée si nécessaire. Sur le groupe de ressources dédié seulement : IAM > Add role assignment > **Reader**, application/identité `aarm-m01-preview`. Ne pas donner Owner, Contributor ou un rôle de souscription à cette identité. Si un groupe vide ne peut pas être créé ou identifié, arrêter.

## 3. Protéger l'environnement GitHub

Dans [Settings > Environments](https://github.com/hubertmichel/agentic-application-reference-model/settings/environments), créer `aarm-m01-azure-preflight`. Autoriser la branche `main` uniquement (deployment branches & tags : selected branches). Ajouter un reviewer humain obligatoire si disponible ; la séparation de branche reste impérative même si le plan de compte ne permet pas cette option.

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
