# M01 v0.3 — Candidat de déploiement isolé

**État : candidat à tester hors ligne. G3 reste NO-GO.** Aucun déploiement ni droit Azure supplémentaire n'est accordé par cette PR. Les étapes ci-dessous constituent un conducteur, pas une autorisation d'exécution. Ne jamais utiliser un compte ou une donnée métier réelle.

## 1. Architecture et séparation des droits

L'application conserve la révision eShop figée et le profil court (13 apps, 7,5 vCPU/15 Gio par ensemble de révisions simples, trois ingress externes). Le patch opt-in `AarmM01Existing=true` réutilise un environnement ACA, ACR et une identité managée existants. Aspire ne doit créer ni registre, ni identité, ni règles RBAC ; le workspace est rattaché à l'environnement. [Documentation Aspire — ressources existantes](https://aspire.dev/integrations/cloud/azure/configure-container-apps/).

| Identité | Portée | Rôle / action |
|---|---|---|
| aarm-m01-preview | rg-aarm-m01-weu-lab01 | Reader existant, inchangé |
| Propriétaire du laboratoire (approbation spécifique) | Groupe exact et futur registre | Bootstrap Bicep et deux assignations RBAC explicitement examinées |
| aarm-m01-deploy (proposition, non créée) | Groupe exact | Contributor seulement sur ce groupe ; aucune gestion RBAC |
| aarm-m01-deploy | ACR Basic du labo uniquement | AcrPush, accès temporaire |
| id-aarm-m01-acrpull (proposition) | ACR Basic du labo uniquement | AcrPull |

Créer une fédération OIDC distincte avec environnement GitHub `aarm-m01-azure-deploy`, main seul, approbation humaine, pas de secret client, pas de bypass, et aucun rôle abonnement. Vérifier l'étendue exacte et la permission d'affecter l'identité managée aux apps. Ne pas promouvoir le Reader. L'ACR proposé utilise les permissions RBAC non-ABAC, admin désactivé ; le réseau public est nécessaire au runner hébergé (authentification obligatoire). Un autre mode nécessite réévaluation. Les services de la plateforme Azure peuvent gérer leur propre infrastructure : vérifier les ressources générées et les politiques du tenant avant validation.

## 2. Contrôles hors ligne (PR)

- Appliquer le patch au SHA amont figé ; compiler l'AppHost.
- Avec des paramètres fictifs pour l'existant, lister les étapes et publier le modèle sans identité Azure, compiler Bicep, vérifier les 13 tailles et interdire toute création de fondations ou rôle dans le modèle applicatif. Signaler un éventuel wrapper abonnement ; ne jamais déployer cet artefact.
- Compiler séparément `bootstrap.bicep` (scope groupe ; ACR Basic, workspace PerGB2018 avec quota journalier 1 GB, identité utilisateur, environnement ACA Consumption). Vérifier les quatre types, absence de ressources imbriquées/RBAC, SKU et région.
- Tests de sélection tarifaire et retries HTTP 429/5xx bornés sur PR. Tarifs live uniquement via workflow manuel distinct ; aucune donnée obsolète présentée comme une mesure nouvelle.

## 3. Préparation et décision G3 (avant toute création)

1. Vérifier à nouveau l'abonnement Sponsorship approuvé, son identifiant non publié, le groupe vide, la région et les quotas ; refuser tout autre groupe. Choisir un ACR globalement disponible (préfixe aarmm01, nom alphanumérique). Vérifier les fournisseurs et la disponibilité des SKU sans enregistrer de fournisseur à l'abonnement sans accord.
2. Actualiser le chiffrage complet (voir [gate](../cloud-gate.fr.md)) : 2 h **incluant nettoyage**, coût prudent cible ≤ 10 EUR, plafond utilisateur 20 EUR. 2,12 EUR compute actif sur les tarifs archivés, mais recouvrement de révisions, logs, images, egress, frais et taxes peuvent s'ajouter ; pas de gratuité présumée. Préférer build sur runner avec push ACR, confirmer le mode réel Aspire et tarif, sinon chiffrer ACR Tasks. Quota logs 1 GB/jour : peut être dépassé, n'est pas un budget. Aucune garantie de coût.
3. Vérifier la configuration de la console, sécurité ingress et authenticité du dashboard ; seuls comptes fictifs, aucune donnée réelle. Le dashboard Aspire n'est pas provisionné lors de la réutilisation de l'environnement : prévoir l'activation dans un atelier ultérieur, après revue coût et accès authentifié.
4. Approbation explicite du propriétaire (bootstrap, identités, rôles, coûts et nettoyage).

## 4. Bootstrap contrôlé (après autorisation seulement)

Exécuter dans une session dédiée, avec l'identité approuvée pour la validation/création (pas Reader). Les variables ci-dessous sont définies par le mainteneur ; aucun identifiant sensible dans le dépôt. Interrompre en cas d'erreur, changement de portée, SKU ou coût.

```bash
set -euo pipefail
: "${APPROVED_SUBSCRIPTION_ID:?Identifiant exact approuvé requis}"
: "${ACR_NAME:?Nom ACR disponible et approuvé requis}"
RG=rg-aarm-m01-weu-lab01
test "$(az account show --query id -o tsv)" = "$APPROVED_SUBSCRIPTION_ID"
test "$(az group show -n "$RG" --query location -o tsv)" = westeurope
test "$(az resource list -g "$RG" --query 'length(@)' -o tsv)" = 0
az deployment group validate -g "$RG" --template-file modules/M01-application/azure-lab/bootstrap.bicep --parameters acrName="$ACR_NAME"
az deployment group what-if -g "$RG" --template-file modules/M01-application/azure-lab/bootstrap.bicep --parameters acrName="$ACR_NAME"
```

Arrêt obligatoire : examiner le résultat (ne jamais publier les valeurs sensibles). Puis, **seulement avec accord G3**, exécuter `az deployment group create` sur ce même modèle, en mode incrémental. Contrôler les ressources et le quota de l'environnement (≥ 7,5 vCPU + marge de chevauchement). Lier AcrPull au principal de l'identité managée et AcrPush au principal de déploiement sur l'ID exact de l'ACR ; confirmer les affectations et attendre leur propagation. Aucun accès sur un autre registre. Aucun déploiement si le coût, le quota ou l'exclusivité du groupe ne sont pas prouvés.

## 5. Déploiement applicatif (prochain workflow manuel à valider)

Paramètres obligatoires de l'AppHost dans un checkout dédié, à appliquer au seul SHA validé :

```bash
export UseFoundry=false AarmM01Lab=true AarmM01Existing=true
export Azure__SubscriptionId="$APPROVED_SUBSCRIPTION_ID"
export Azure__ResourceGroup=rg-aarm-m01-weu-lab01
export Azure__Location=westeurope Azure__AllowResourceGroupCreation=false
export Parameters__existingResourceGroup="$Azure__ResourceGroup"
export Parameters__existingAcrName="$ACR_NAME"
export Parameters__existingEnvName=cae-aarm-m01-weu-lab01
export Parameters__existingIdentityName=id-aarm-m01-acrpull
```

Utiliser le CLI Aspire 17.0.0, l'identité séparée et l'environnement protégé. Revoir la configuration de build, l'image réelle, les volumes, les mots de passe générés, les paramètres réseau et les étapes `aspire deploy --list-steps --non-interactive` avant tout `aspire deploy`. Ne pas déployer le modèle publié à portée abonnement. Aucun workflow d'écriture activé par cette PR. Le déploiement n'est pas réputé fonctionnel tant que les 13 apps et les parcours métier ne sont pas contrôlés.

## 6. Démonstration et nettoyage

- Fixer heure de fin et responsable en amont ; réserver du temps à la suppression, arrêter en cas d'écart ou d'échec.
- Vérifier les 13 apps saines, leur mode de révisions simple et replicas réels, la page catalogue, session, panier, commande fictive, historique. Captures anonymisées et logs expurgés seulement.
- Surveiller consommation, révisions et ingestion. Une alerte budget n'arrête pas la facturation.
- Ne pas utiliser `aspire destroy` sans inventaire et autorisation : il peut supprimer le groupe entier. Procéder à la suppression du seul labo après confirmation, vérifier qu'il n'y a pas de ressources résiduelles et retirer la fédération/permissions temporaires. Vérifier le coût facturé ultérieurement (latence Azure).
- Consigner les résultats et échecs dans le journal ; valider G4/G5 avant M02.
