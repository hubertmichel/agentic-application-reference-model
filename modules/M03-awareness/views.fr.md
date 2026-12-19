# M03.2 • Deux lectures de la même application

> **M03.2e** — [Modèle eShop complet et procédure actuelle](health.fr.md). Les commandes Catalogue ci-dessous documentent la recette historique.

## 1. Azure Monitor Health Models — parcours catalogue

Le [fichier Bicep](azure.catalog.bicep) cible un modèle dédié déjà existant. Ce fichier ajoute des ressources enfants. Aucune identité, permission, alerte ou collecte supplémentaire ne figure dans le modèle.

```mermaid
flowchart TD
  root["Racine existante"] -->|Impact bloqué vers la racine| journey["Afficher le catalogue"]
  journey --> webapp --> catalog-api --> postgres
```

Le parcours et la liaison à la racine sont des choix de conception. Les deux dernières relations proviennent de M02. Si le lien vers catalogdb change, la génération échoue. La propagation se lit de bas en haut. Le réglage Suppressed sur le parcours isole la racine. Les trois autres entités utilisent Standard. Le graphe seul ne prouve aucune disponibilité. Pour M03.3, examiner séparément la fraîcheur, le produit et le prix visibles, les erreurs API et les opérations sur catalogdb.

### Prochains déploiements en Bicep

1. Confirmer la prise en charge du fournisseur Microsoft.CloudHealth et de la version 2026-11-01 dans la région du modèle. Vérifier les droits, la tarification et la durée. Si le modèle dédié manque, suspendre la recette.
2. Relever le nom du modèle et le nom technique de sa racine dans Azure. Les fournir aux paramètres modelName et rootEntityName. Contrôler que les noms aarm- du fichier sont libres.
3. Examiner une simulation ARM en mode incrémental. Pour un modèle vierge, attendre quatre entités et quatre relations ajoutées. Pour le laboratoire déjà configuré, attendre zéro changement fonctionnel. Examiner toute différence avant de continuer. Arrêter en cas d’écart. Un déploiement effectif nécessite son propre accord.
4. Si déployé, vérifier le sens des quatre relations dans le canevas et le réglage Suppressed. Ne pas publier de taux de réussite. Conserver un relevé expurgé.
5. Pour nettoyer après accord, retirer uniquement les quatre relations créées puis les quatre entités créées. Préserver la racine et le modèle d’origine.

## 2. Grafana — explorer les dépendances

Importer [le dashboard](grafana.dashboard.json) comme nouvelle copie dans une instance Grafana disposant de TestData et du panneau Node Graph. Sélectionner la source TestData à l’import. Ne pas remplacer un tableau existant. La vue Grafana agrégée du portail utilisée en M02 ne garantit pas cette capacité d’import.

- Panneau 1 — 13 nœuds et 25 liens. Le violet identifie le chemin catalogue. Survoler catalog-api → postgres et vérifier la référence catalogdb.
- Panneau 2 — 10 nœuds dont PostgreSQL et 9 liens. Il affiche un chemin par consommateur. Les chemins alternatifs restent dans le premier panneau.
- Les séries nodes et edges sont des CSV embarqués. Le sélecteur temporel ne change pas ces données. Si le panneau reste vide, vérifier la source, le scénario CSV Content et les champs id, source et target. Supprimer uniquement la copie importée à la fin de la démonstration.

## Limites et sources

Le [journal](journal.md) distingue la recette ARM dans Azure, le test API Grafana et le contrôle de compilation Bicep. Le [comparatif illustré](comparison.fr.md) documente le rendu Grafana. La réaction à une panne réelle reste à vérifier. Aucune ressource cloud nécessaire à la génération. Une instance Grafana hébergée peut entraîner des frais.

- [Propagation Azure Monitor](https://learn.microsoft.com/fr-fr/azure/azure-monitor/health-models/concepts)
- [Entités ARM](https://learn.microsoft.com/en-us/azure/templates/microsoft.cloudhealth/2026-11-01/healthmodels/entities) et [relations ARM](https://learn.microsoft.com/en-us/azure/templates/microsoft.cloudhealth/2026-11-01/healthmodels/relationships)
- [Grafana Node Graph](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/node-graph/) et [TestData](https://grafana.com/docs/grafana/latest/datasources/testdata/query-editor/)

## Procédure Bicep pour lab01

Depuis modules/M03-awareness, utiliser Azure CLI 2.53 ou supérieure avec une version récente de Bicep. Le [fichier de paramètres](azure.catalog.lab01.bicepparam) indique le modèle existant et sa racine. Il référence le Bicep par la directive using. Pour un autre environnement, créer un fichier de paramètres distinct.

### Compiler et contrôler sans déployer

    set -euo pipefail
    out="$(mktemp -d)"
    python3 graph.py
    az bicep build --file azure.catalog.bicep --outfile "$out/catalog.json"
    az bicep build-params --file azure.catalog.lab01.bicepparam --outfile "$out/lab01.json"
    python3 check_bicep.py "$out/catalog.json" "$out/lab01.json"

Le [JSON ARM](azure.catalog.arm.json) est une référence issue de graph.py. Ne pas l’écraser avec la compilation. En cas d’évolution de la topologie, modifier graph.py et le Bicep ensemble puis régénérer les références avec python3 graph.py --write. Vérifier les différences et les tests.

### Simuler dans la session Azure autorisée

    sub="$(az account show --query id -o tsv)"
    [[ "$sub" == *ebf0 ]] || exit 1
    rg=rg-aarm-m01-weu-lab01
    model=hm-aarm-m03-weu-lab01
    [[ "$(az resource show --subscription "$sub" -g "$rg" --resource-type Microsoft.CloudHealth/healthmodels -n "$model" --query location -o tsv)" == westeurope ]] || exit 1
    az deployment group what-if --subscription "$sub" -g "$rg" --mode Incremental --parameters azure.catalog.lab01.bicepparam

Le suffixe sert de repère. Vérifier l’abonnement complet avant exécution. Le modèle et sa racine doivent déjà exister. Aucune identité ni alerte ne doit être ajoutée.

### Appliquer après examen de la simulation

Dans la même session, uniquement si le changement est approuvé et nécessaire, exécuter la commande suivante.

    az deployment group create --subscription "$sub" -g "$rg" --name aarm-m03-catalog --mode Incremental --parameters azure.catalog.lab01.bicepparam

Contrôler les huit opérations puis les quatre liens et leurs impacts dans Designer. Le mode incrémental conserve les ressources absentes du modèle. La PR n’exécute ni what-if ni create.

[Déploiement Bicep avec Azure CLI](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-cli)
