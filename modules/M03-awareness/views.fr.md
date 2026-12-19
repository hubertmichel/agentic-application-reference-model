# M03.2 • Deux lectures de la même application

## 1. Azure Monitor Health Models — parcours catalogue

Le [modèle ARM](azure.catalog.arm.json) cible un modèle dédié déjà existant. Ce fichier ajoute des ressources enfants. Aucune identité, permission, alerte ou collecte supplémentaire ne figure dans le modèle.

```mermaid
flowchart TD
  root["Racine existante"] -->|Impact bloqué vers la racine| journey["Afficher le catalogue"]
  journey --> webapp --> catalog-api --> postgres
```

Le parcours et la liaison à la racine sont des choix de conception. Les deux dernières relations proviennent de M02. Si le lien vers catalogdb change, la génération échoue. La propagation se lit de bas en haut. Le réglage Suppressed sur le parcours isole la racine. Les trois autres entités utilisent Standard. Le graphe seul ne prouve aucune disponibilité. Pour M03.3, examiner séparément la fraîcheur, le produit et le prix visibles, les erreurs API et les opérations sur catalogdb.

### Recette cloud ultérieure, sous autorisation

1. Confirmer la prise en charge du fournisseur Microsoft.CloudHealth et de la version 2026-11-01 dans la région du modèle. Vérifier les droits, la tarification et la durée. Si le modèle dédié manque, suspendre la recette.
2. Relever le nom du modèle et le nom technique de sa racine dans Azure. Les fournir aux paramètres modelName et rootEntityName. Contrôler que les noms aarm- du fichier sont libres.
3. Examiner une simulation ARM en mode incrémental. Attendre quatre entités et quatre relations ajoutées, sans modification ni suppression. Arrêter en cas d’écart. Un déploiement effectif nécessite son propre accord.
4. Si déployé, vérifier le sens des quatre relations dans le canevas et le réglage Suppressed. Ne pas publier de taux de réussite. Conserver un relevé expurgé.
5. Pour nettoyer après accord, retirer uniquement les quatre relations créées puis les quatre entités créées. Préserver la racine et le modèle d’origine.

## 2. Grafana — explorer les dépendances

Importer [le dashboard](grafana.dashboard.json) comme nouvelle copie dans une instance Grafana disposant de TestData et du panneau Node Graph. Sélectionner la source TestData à l’import. Ne pas remplacer un tableau existant. La vue Grafana agrégée du portail utilisée en M02 ne garantit pas cette capacité d’import.

- Panneau 1 — 13 nœuds et 25 liens. Le violet identifie le chemin catalogue. Survoler catalog-api → postgres et vérifier la référence catalogdb.
- Panneau 2 — 10 nœuds dont PostgreSQL et 9 liens. Il affiche un chemin par consommateur. Les chemins alternatifs restent dans le premier panneau.
- Les séries nodes et edges sont des CSV embarqués. Le sélecteur temporel ne change pas ces données. Si le panneau reste vide, vérifier la source, le scénario CSV Content et les champs id, source et target. Supprimer uniquement la copie importée à la fin de la démonstration.

## Limites et sources

La recette locale reproduit les fichiers et vérifie leur structure. L’import Grafana et la validation ARM côté Azure restent à effectuer. Aucune ressource cloud nécessaire à la génération. Une instance Grafana hébergée peut entraîner des frais.

- [Propagation Azure Monitor](https://learn.microsoft.com/fr-fr/azure/azure-monitor/health-models/concepts)
- [Entités ARM](https://learn.microsoft.com/en-us/azure/templates/microsoft.cloudhealth/2026-11-01/healthmodels/entities) et [relations ARM](https://learn.microsoft.com/en-us/azure/templates/microsoft.cloudhealth/2026-11-01/healthmodels/relationships)
- [Grafana Node Graph](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/node-graph/) et [TestData](https://grafana.com/docs/grafana/latest/datasources/testdata/query-editor/)
