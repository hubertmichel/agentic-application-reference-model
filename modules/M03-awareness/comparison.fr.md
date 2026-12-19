# eShop dans Azure Monitor Health Models et Grafana

**Planete IT · AARM · M03.2e** | Contoso Commerce | 19 décembre 2026

**Les deux outils représentent désormais les mêmes 13 composants et les mêmes 25 dépendances techniques.** Chaque couple consommateur–dépendance a été vérifié dans le Designer Azure, les données du panneau Grafana et le graphe AARM.

## Pourquoi Azure affiche-t-il six liens de plus ?

| Périmètre vérifié | Azure Monitor Health Models | Grafana Node Graph |
|---|---|---|
| Application | 10 modules applicatifs et 3 composants d’infrastructure | Les mêmes 13 composants |
| Relations techniques | 25, dont 5 vers PostgreSQL et 7 vers le bus de messages | Les mêmes 25 relations orientées |
| Organisation métier | Racine du modèle et parcours Catalogue eShop | Le violet repère le chemin du catalogue |
| Total de la vue générale | 15 entités et 31 relations | 13 nœuds et 25 liens |
| Usage opérationnel | Définir comment l’état d’un enfant affecte ses parents | Examiner les dépendances et prioriser les vérifications |

La racine rejoint quatre entrées directement, mobile-bff, webhooksclient, order-processor et payment-processor. Deux autres liens passent par le parcours Catalogue pour rejoindre webapp. Ces six liens structurent la lecture métier. Ils ne représentent aucun appel réseau supplémentaire.

## 01 · Azure — le modèle déployé

![Designer Azure du modèle complet en West Europe](screenshots/M03_Azure_eShop.jpg)

La première ligne conserve le chemin Catalogue eShop → webapp → catalog-api → postgres. Les autres branches rejoignent les dépendances partagées. Une seule entité PostgreSQL dessert cinq consommateurs. À droite, Redis est relié au panier et le bus de messages à sept composants.

| Étape | Entités | Relations |
|---|---:|---:|
| Catalogue avant extension, racine comprise | 5 | 4 |
| Ajouts validés dans les opérations Azure | 10 | 27 |
| Inventaire final du Designer | **15** | **31** |

## 02 · Grafana — le même périmètre technique

![Topologie complète de la déclaration eShop dans Grafana](screenshots/grafana-1.png)

Dans Grafana, suivre les flèches du consommateur vers la dépendance. Les cercles violets repèrent webapp, catalog-api et postgres. La couleur et le sélecteur temporel ne renseignent pas sur leur disponibilité. Les données proviennent de CSV embarqués dans TestData.

## 03 · Azure — quel défaut doit remonter ?

![Configuration de basket-api dans le Designer avec Suppressed sélectionné](screenshots/M03_Azure_Basket.jpg)

Le panier dépend de Redis, d’identity-api et du bus. Si Redis se dégrade, faut-il déclarer toute la boutique indisponible ? Pour le moment, les dix nouvelles entités utilisent `Suppressed`. La capture montre ce réglage sur basket-api. Son état ne remonte donc pas à webapp. Les trois composants techniques du chemin Catalogue gardent `Standard` et le parcours reste isolé de la racine.

**Décision à prendre avant d’activer la propagation** — Mesurer séparément la consultation d’un produit et l’ajout au panier. Une panne du panier peut empêcher l’achat alors que la fiche produit reste accessible.

## 04 · Grafana — qui vérifier si PostgreSQL ralentit ?

![Graphe des neuf consommateurs potentiels de PostgreSQL](screenshots/grafana-2.png)

Le second panneau conserve un chemin court par consommateur vers PostgreSQL. Il contient 10 nœuds et 9 liens, base comprise.

- **Cinq consommateurs directs** — catalog-api, identity-api, order-processor, ordering-api et webhooks-api.
- **Quatre consommateurs indirects** — webapp, mobile-bff, basket-api et webhooksclient.

Commencer par la requête concernée. Pour le catalogue, corréler l’affichage du produit et de son prix avec la latence de catalog-api et les opérations sur catalogdb. Pour le panier, la référence à identity-api peut relever de la configuration. Vérifier son utilisation dans une trace avant d’attribuer un incident à PostgreSQL.

## Ce que la recette confirme

Le déploiement **CustomDeployment-20261219182203** a réussi en West Europe. La comparaison préalable du Designer et de la référence ARM contrôlée par compilation Bicep a isolé les 37 ajouts. Le portail a validé ce sous-ensemble incrémental. Aucune simulation ARM what-if distincte n’a été exécutée. Les 37 noms correspondent aux opérations réussies.

Les deux captures Azure proviennent du modèle après déploiement. Grafana 12.3.2 a rendu les deux panneaux sur une instance temporaire lors de la PR #23. Les PNG obtenus sont identiques à ceux de M03.2d. La topologie Grafana était déjà complète.

**M03.3** — Ajouter des signaux horodatés, fixer leur durée de validité et vérifier les transitions de santé pendant un essai contrôlé. Cette recette vérifie la structure. Aucun incident n’a été provoqué et la disponibilité reste inconnue.

[Relevé Azure](deployment.eshop.json) · [Exécution Grafana](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50516119541/job/155870935837) · [Modèle Bicep](https://github.com/hubertmichel/agentic-application-reference-model/blob/da3f33059e7ea672ef0a49d273daf75d0f863b6b/modules/M03-awareness/azure.eshop.bicep) · [Comparatif initial](https://github.com/hubertmichel/agentic-application-reference-model/blob/da3f33059e7ea672ef0a49d273daf75d0f863b6b/modules/M03-awareness/comparison.fr.md)
