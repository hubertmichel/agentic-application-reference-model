# M01 — Runbook Azure (West Europe)

## Contraintes approuvées
- Région : `westeurope`.
- Plafond : 20 € ; session de démonstration courte, proposée à 2 heures maximum, nettoyage compris. Estimation conservatrice exigée avant déploiement ; ne pas promettre un plafond technique.
- Abonnement Microsoft Azure Sponsorship explicitement choisi (héberge également d’autres projets) ; groupe **précréé, vide et dédié** : `rg-aarm-m01-weu-lab01`. Ne jamais utiliser un autre groupe et ne jamais toucher aux autres ressources.
- La CI de preview et de tarifs ne reçoit aucun accès Azure. Le préflight distinct reçoit uniquement Reader au groupe exact. Un déploiement éventuel nécessitera une identité ou session distincte, approuvée et strictement bornée. Aucune valeur d’identification/secrète à commiter.
- Foundry désactivé, aucune donnée réelle. Les conteneurs PostgreSQL, Redis et RabbitMQ de l’exemple sont réservés au laboratoire.

## Prévisualisation sans abonnement
Le workflow **M01 Azure offline preview** installe Aspire CLI 17.0.0 et génère des artefacts par `aspire publish`, sans login Azure, sans OIDC ni provisioning. Il compile les fichiers Bicep localement et publie uniquement un inventaire de types, SKUs, CPU, mémoire et échelle, avec champs inconnus explicitement signalés. Les modules imbriqués peuvent répéter les ressources ; ne pas sommer les entrées avant revue. En cas d’échec ou d'expressions non résolues, générer et examiner le plan dans une session de test contrôlée. Cette étape ne vaut pas autorisation de déployer.

## Profil laboratoire borné et connexion OIDC
Utiliser le [profil Azure M01](azure-lab/README.md) et le [préflight OIDC en lecture seule](oidc-preflight.fr.md). Le profil n'est accepté que si les Bicep compilés prouvent les 13 applications à un seul réplica, avec CPU et mémoire explicitement dimensionnés. Pour l'Azure réel, le chemin d'authentification/provisioning devra être revu ; ne pas élever les droits Reader du préflight. Le parcours historique interactif ci-dessous reste une référence ; ne pas lancer de déploiement sans avoir revu la procédure pour le groupe dédié et les limites.

## G3 — Préflight et revue de coût

Depuis le checkout eShop figé dont les tests locaux ont réussi :

```bash
az login
az account show --query '{name:name, tenant:tenantId, subscription:id}' -o table
# Sélectionner explicitement l'abonnement de test avec az account set --subscription ...
az account list-locations --query "[?name=='westeurope'].name" -o tsv
# Contrôler aussi avec le portail Azure les quotas et disponibilités de la région.
export Azure__SubscriptionId="$(az account show --query id -o tsv)"
export Azure__Location=westeurope
export Azure__ResourceGroup="rg-aarm-m01-weu-lab01"
export AarmM01Lab=true
export UseFoundry=false
aspire deploy --list-steps
aspire publish --list-steps
```

Vérifier le groupe exact, appliquer le patch Azure-only via `azure-lab/apply.sh` et utiliser Aspire CLI 17.0.0. Aucun identifiant dans les logs publics. Les listes d’étapes sont des inspections de pipeline, **pas** des estimations ARM, ni des garanties de ressources. Utiliser `aspire publish` pour produire les artefacts à analyser si les étapes sont jugées non provisionnantes pour la révision et le contexte ; examiner les fichiers générés, notamment profils, ressources, SKUs, allocation CPU/mémoire, min/max de réplicas, réseau, stockage, registre et logs. Si une étape est incertaine, arrêter et revoir le modèle.

Avant toute exécution de `aspire deploy`, calculer une estimation avec [Azure Pricing Calculator](https://azure.microsoft.com/pricing/calculator/), tarifs West Europe en EUR (ou devise et conversion justifiée). Ne compter aucun crédit gratuit supposé disponible. Enregistrer estimation et date :

| Poste | Entrées à relever dans le plan | Calcul prudent |
|---|---|---|
| Container Apps | Nombre d’apps, profils, réplicas maximaux, vCPU et Gio, durée | Tarif actif × ressources × durée, toutes répliques ; requêtes en plus |
| Registre | SKU, durée et stockage/push/pull | Tarif SKU et stockage/transferts |
| Observabilité | Destination, ingestion et rétention | Tarif par Gio et éventuels frais fixes |
| Données / disque / réseau | Volumes, snapshots, IP, sorties réseau, composants dédiés | Tarifs par ressource |
| Autres | Tout service ajouté, frais et taxes applicables | Inclure une réserve de sécurité |

Ajouter la durée totale création + essai + destruction et une marge pour le retard de suppression. Proposition de seuil technique de go/no-go : estimation prudente ≤ 10 € et marge jusqu'à 20 €. Si estimation indisponible, supérieure au seuil, profil dédié, quotas incompatibles, ou nettoyage non préparé : **STOP** et revoir avec Michel. Un budget Azure et ses alertes ne bloquent pas les dépenses ; les données de coût peuvent être retardées. Configurer alertes à 50/80/100 % sur le périmètre si disponible ; surveiller l’heure d’expiration, planifier une alerte locale indépendante et ne pas laisser la session sans surveillance.

## G4 — Déploiement manuel après approbation G3

**BLOQUÉ pour ce pilote tant que le chemin de provisioning n'est pas corrigé et validé.** Le groupe est précréé, vide et contrôlé par le préflight. Le modèle Aspire publié inclut une création au scope souscription et une attribution RBAC. Ne pas exécuter `aspire deploy` tel quel. Vérifier le [plan de revue cloud](cloud-gate.fr.md) : le chemin doit réutiliser exactement le groupe précréé, éviter toute création de groupe et toute permission au scope souscription, isoler l'attribution RBAC nécessaire et passer une validation/what-if du plan avant autorisation.

Le processus natif provisionne des ressources et peut facturer dès le démarrage. Interrompre en cas d’écart au plan et nettoyer les ressources partielles. Ne pas publier de jeton ou de sortie complète contenant des valeurs sensibles.
```bash
az resource list --resource-group "$Azure__ResourceGroup" --subscription "$Azure__SubscriptionId" --query '[].{type:type,name:name}' -o table
az containerapp list --resource-group "$Azure__ResourceGroup" --subscription "$Azure__SubscriptionId" --query '[].{name:name,ingress:properties.configuration.ingress.external,health:properties.runningStatus}' -o table
```

Contrôler l’accès au dashboard (authentification obligatoire), l’exposition externe limitée aux services requis, l’état des révisions et des dépendances. Les API d’identité et BFF peuvent être exposées par le modèle amont : vérifier au lieu de présumer. Ouvrir la boutique, parcourir le catalogue, se connecter avec le compte de démonstration, ajouter un produit, passer une commande fictive, vérifier l’historique. Capturer uniquement les écrans expurgés. Si une dépendance n’est pas saine, ne pas déclarer G4 réussi.

## G5 — Nettoyage dans la même session

Attention : `aspire destroy` supprime le **groupe entier**. Vérifier l’abonnement et la liste des ressources du groupe dédié ; confirmer manuellement uniquement si elles appartiennent toutes au laboratoire. Ne jamais utiliser --yes sur un groupe partagé.
```bash
az account show --query id -o tsv
az resource list --resource-group "$Azure__ResourceGroup" --subscription "$Azure__SubscriptionId" -o table
aspire destroy
az group exists --name "$Azure__ResourceGroup" --subscription "$Azure__SubscriptionId"
# Attendu false une fois la suppression terminée.
```
Si une création partielle échoue ou la destruction Aspire ne fonctionne pas, identifier le groupe exact et utiliser le portail pour supprimer uniquement le groupe dédié après la même revue. Vérifier les ressources hors groupe éventuellement produites, les frais retardés (Cost Analysis), et consigner heure, preuve de suppression et coût final lorsque disponible.

Sources vérifiées : [Aspire deployment](https://aspire.dev/deployment/azure/container-apps/), [publish](https://aspire.dev/reference/cli/commands/aspire-publish/), [billing Container Apps](https://learn.microsoft.com/azure/container-apps/billing), [budgets Azure](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets), [upstream pinned README](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/README.md).
