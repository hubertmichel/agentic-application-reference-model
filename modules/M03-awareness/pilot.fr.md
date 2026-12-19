# M03.6 · Le catalogue répond-il à temps ?

**Planete IT · Contoso Commerce · 19 décembre 2026 · Azure West Europe**

Les quinze sessions indépendantes ont toutes affiché la montre Adventurer GPS Watch au prix de 199,99 USD avec un lien vers la fiche 99. Toutes ont respecté le seuil de deux secondes. Le maximum observé est de **1 539 ms**.

## Mesures du pilote

| Lot | Fin UTC | HTTP 200 | Conformes | ≤ 2 s | Maximum |
|---|---|---:|---:|---:|---:|
| 1 | 18:55:05 | 5/5 | 5/5 | 5/5 | 1 539 ms |
| 2 | 18:59:58 | 5/5 | 5/5 | 5/5 | 1 265 ms |
| 3 | 19:04:58 | 5/5 | 5/5 | 5/5 | 1 237 ms |

[Exécution GitHub](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50526399686) · [Données agrégées](business.observed.json)

Les temps incluent le chargement du document et la vérification du lien visible par Chrome. Trois lots mesurés sur une dizaine de minutes décrivent une fenêtre de laboratoire. Ils ne donnent ni la disponibilité mensuelle, ni un p95. Le paiement et la commande restent hors du test.

## Comment lire Grafana

![Tableau privé du dernier lot](screenshots/M036_Grafana.jpg)

Les six panneaux interrogent la dernière ligne admissible. Comparer la durée et les compteurs à la dernière ligne du tableau ci-dessus. L’âge est mesuré au moment de la requête. À partir de quinze minutes sans nouvelle mesure, la requête ne renvoie plus de ligne. Une vue vide demande de contrôler la fraîcheur de la collecte avant de diagnostiquer eShop.

## Pourquoi la racine reste verte

![Graphe Azure et branche métier indépendante](screenshots/M036_Graphe.jpg)

Les 13 applications ont conservé leur signal mémoire. La branche « Catalogue · produit et prix » évalue les visites indépendamment du parcours technique. La racine ne reçoit pas les dégradations de cette nouvelle branche.

![Score métier et historique du signal](screenshots/M036_Score.jpg)

La première évaluation a renvoyé Unknown sans ligne disponible. La requête du signal a ensuite retourné zéro dans Log Analytics. À 19 h 01 UTC, les 16 entités étaient Healthy. Ce contrôle a eu lieu entre les lots 2 et 3. La transition du gris au vert montre le démarrage de la collecte. Les états dégradé et indisponible ont été testés hors ligne uniquement.

## Journal de mise en service

1. Déploiement 20261219194750 des ressources de collecte dans lab01. L’identité de publication est limitée à la règle. Le rôle de lecture du modèle est conditionné à AarmCatalog_CL.
2. Le [premier lancement](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50526125213) a échoué avant les visites. Le déploiement 20261219195401 a aligné la fédération sur les identifiants immuables du propriétaire et du dépôt.
3. Déploiement 20261219195545 du signal et de sa relation sans propagation. La règle lit le dernier lot toutes les cinq minutes.
4. Le déploiement 20261219195903 a créé le tableau mais refusé son enveloppe JSON. Le déploiement 20261219200048 a appliqué la spécification v2 seule. Le déploiement 20261219200244 a rétabli l’affichage précis en millisecondes.
5. Le workflow manuel s’arrête après trois lots. Le modèle continue d’interroger les journaux tant que le signal est installé. Aucune planification ni alerte ajoutée.

