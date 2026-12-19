# Azure Monitor Health Models et Grafana

**Planete IT · AARM · M03.2d**   |   Contoso Commerce / eShop   |   19 décembre 2026

**Si PostgreSQL ralentit, le client peut-il encore consulter les produits ?** Grafana indique quels services examiner. Azure décrit comment leur état pourrait affecter le catalogue. Pour répondre au client, il manque une mesure du parcours réel.

## Deux décisions différentes

| Question | Azure Monitor Health Models | Grafana Node Graph |
|---|---|---|
| Que lit l’équipe ? | Le parcours Catalogue eShop, sa racine et trois composants techniques | Les 13 composants et 25 relations déclarés, puis un extrait centré sur PostgreSQL |
| Que signifie une flèche ? | Le parent dépend de l’enfant. L’état remonte en sens inverse selon la règle d’impact | Le consommateur pointe vers sa dépendance. Certaines références concernent uniquement la configuration |
| Qui calcule l’impact ? | Le modèle porte les règles de propagation. Aucun signal n’alimente cette recette | Le script AARM calcule les chemins. Grafana affiche les CSV de TestData |
| Que versionner ? | Le Bicep et ses paramètres pour le modèle dédié existant | Le graphe source, le générateur et le tableau de bord JSON |
| Quand ouvrir la vue ? | Pour vérifier si une dégradation doit remonter au service métier | Pour rechercher les autres consommateurs d’une dépendance partagée |

**Choix pour AARM** — Conserver les deux vues. Le graphe de référence décrit les dépendances. L’équipe choisit ensuite les parcours à surveiller et les règles qui traduisent un défaut technique en impact métier.

## 01 · Azure — suivre le parcours catalogue

![Designer Azure avec la racine, Catalogue eShop, webapp, catalog-api et postgres](screenshots/M03_Azure_Designer.jpg)

Lire de gauche à droite pour retrouver les dépendances. Pour examiner la remontée d’un état, partir de la droite. Les trois enfants techniques utilisent `Standard`. Le modèle déployé en West Europe reprend uniquement le parcours sélectionné. Les autres consommateurs de PostgreSQL restent hors de cette vue.

## 02 · Azure — repérer où la propagation s’arrête

![Onglet General de Catalogue eShop avec Suppressed sélectionné](screenshots/M03_Azure_Impact.jpg)

Le réglage `Suppressed` isole la racine de l’état du catalogue. Même si ce parcours se dégradait, cette branche seule ne ferait pas changer la racine. Son dernier état relevé est `Unknown`. Sans signal, aucune conclusion de disponibilité n’est possible.

## 03 · Grafana — retrouver le même chemin

![Vue générale des 13 composants et 25 relations déclarées](screenshots/grafana-1.png)

Repérer les trois cercles violets, puis suivre `webapp → catalog-api → postgres`. Le violet balise le parcours. La fenêtre « Last 1 hour » ne filtre pas les CSV statiques. Les 10 composants applicatifs et les 3 composants d’infrastructure proviennent du graphe déclaré.

## 04 · Grafana — prioriser les vérifications

![PostgreSQL et ses neuf consommateurs potentiels](screenshots/grafana-2.png)

Le second panneau conserve un chemin court par consommateur vers la base. Il contient donc **10 nœuds et 9 liens**, PostgreSQL compris.

- **Cinq consommateurs directs** — catalog-api, identity-api, order-processor, ordering-api et webhooks-api.
- **Quatre consommateurs indirects** — webapp, mobile-bff, basket-api et webhooksclient.

Un exemple illustre le risque de faux positif. `basket-api` référence `identity-api` pour sa configuration. Avant de conclure à une panne du panier, vérifier sur une trace si la requête concernée appelle réellement ce service.

## Prochaine expérience · M03.3

1. Vérifier qu’une requête de consultation retourne le produit et le prix attendus. Horodater le résultat et fixer une durée de validité.
2. Corréler cette requête avec les erreurs et la latence de catalog-api puis avec les opérations sur catalogdb. Si la mesure est périmée, conserver un état inconnu.
3. Lors d’un essai isolé et autorisé, comparer avant, pendant et après une dégradation. Vérifier la remontée jusqu’au catalogue et l’isolation de la racine. Documenter aussi le retour à la normale.

## Provenance et reproduction

Azure a été consulté en lecture seule dans Designer. Le déploiement initial utilisait ARM. Le Bicep est désormais la source pour les prochains déploiements. Aucune panne ni modification Azure pendant cette comparaison.

Grafana 12.3.2 a exécuté le tableau de bord sur une instance temporaire dans GitHub Actions. Le contrôle API vérifie les données. Le navigateur vérifie le cadrage des libellés puis enregistre les deux PNG. Le workflow M03 awareness conserve l’artefact m03-grafana sept jours. [Cette exécution](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50515361066) a produit les captures retenues.

[Recette et sources du module](https://github.com/hubertmichel/agentic-application-reference-model/tree/main/modules/M03-awareness) · [Microsoft Learn](https://learn.microsoft.com/fr-fr/azure/azure-monitor/health-models/concepts) · [Grafana Node Graph](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/node-graph/)
