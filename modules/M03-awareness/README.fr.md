# M03.0 et M03.1 — Identifier Contoso Commerce

Planete IT • Michel Hubert • [English](README.md) • [Architecture](architecture.mmd) • [Journal](journal.md)

## M03.0 — Ce que l’application peut affirmer

Un opérateur demande « Quelle version répond actuellement aux clients ? ». Le dépôt indique la révision retenue pour construire le laboratoire. La capture Azure ne contient aucune empreinte de l’image en cours d’exécution. La seule réponse justifiée est donc « version déployée inconnue ».

Le module relie trois sources versionnées à une identité stable. Il prépare le niveau A2 du modèle AARM. L’évaluation de la santé, le diagnostic et l’exécution restent hors périmètre. Aucun agent ne reçoit de droit d’action.

| Source | Information retenue | Limite |
|---|---|---|
| [M01](../M01-application/upstream.sha) | Révision source de dotnet/eShop | Version déployée inconnue |
| [Carte M02](../M02-observability/dependency-map.json) | Noms et types de 13 composants déclarés | Aucun appel observé |
| [Capture M02](../M02-observability/evidence/2026-12-19-baseline.json) | Région, fenêtre UTC et effectif du laboratoire | Un effectif égal ne prouve pas une correspondance composant par composant |

## M03.1 — Contrat d’identité

Le [manifeste](application.manifest.json) distingue l’application stable contoso-commerce de son environnement lab01. Ces deux identifiants sont des choix de modélisation. Le profil de ce laboratoire fixe Azure Container Apps en West Europe. Les chemins de preuve partent du dossier modules. Le [schéma JSON](application.schema.json) ferme les objets aux propriétés supplémentaires. Le contrôle Python vérifie aussi la correspondance aux sources et l’unicité des identifiants.

Depuis la racine du dépôt avec Python 3.10 ou plus récent, sans paquet supplémentaire, exécuter les deux commandes suivantes.

    python3 modules/M03-awareness/identity.py
    python3 -m unittest discover -s modules/M03-awareness -p 'test_*.py' -v

**Recette.** Les deux commandes doivent réussir. Relire les dix composants applicatifs et les trois composants techniques. Vérifier que la révision déployée reste nulle, la santé inconnue et la liste des actions vide. Une révision discordante, un doublon ou une capture hors périmètre doivent faire échouer le contrôle. Les tests emploient des copies en mémoire ou temporaires.

**Évolution.** Examiner toute divergence avant de régénérer. Pour une évolution intentionnelle, vérifier les sources puis exécuter la première commande avec --write. Elle remplace les deux JSON locaux. Examiner le diff et relancer la recette. Une nouvelle région, fenêtre ou composition exige de revoir le profil et les tests. Conserver les preuves historiques.

**Coût et nettoyage.** Aucun appel Azure, secret ou déploiement. Seul le temps du runner GitHub dépend du forfait. Les tests suppriment leurs copies temporaires. Le nettoyage du laboratoire M01/M02 reste distinct.

**Suite proposée.** M03.2 construira les relations entre identifiants déclarés. M03.3 devra vérifier la fraîcheur des observations avant de qualifier la santé. Les changements, la synthèse, la consultation en lecture seule et la recette pédagogique suivront.

## M03.2 — Graphe et impact potentiel

Le [graphe](application.graph.json) reprend les 13 composants et les 25 dépendances déclarées. Une flèche va du consommateur vers sa dépendance. Pour simuler une perte, le calcul remonte les flèches en largeur et retient un plus court chemin par consommateur. Il exclut les rappels et attentes de démarrage. Une référence d’identité ou une route ne prouve aucun appel effectif.

    python3 modules/M03-awareness/graph.py --impact postgres
    python3 modules/M03-awareness/graph.py --impact redis
    python3 -m unittest discover -s modules/M03-awareness -p 'test_*.py' -v

[Scénario PostgreSQL](impact.postgres.json) — cinq consommateurs directs et quatre indirects. Vérifier en priorité l’affichage du catalogue, la connexion et les commandes. Tester le panier séparément car son chemin passe par la configuration d’identité. Le nombre de clients en échec reste inconnu.

[Deux variantes et recette](views.fr.md) • [Azure Monitor en Bicep](azure.eshop.bicep) • [Paramètres du laboratoire](azure.eshop.lab01.bicepparam) • [Grafana](grafana.dashboard.json). Après revue des sources, graph.py --write régénère les quatre fichiers JSON de M03.2. Le JSON ARM reste la référence de comparaison. Le générateur ne remplace jamais le Bicep. Le paramètre --impact modifie uniquement le rapport du terminal.

## M03.2d — Azure Monitor Health Models et Grafana

[Comparer les deux vues à partir de quatre captures d’écran](comparison.catalog.fr.md). Suivre la branche Catalogue puis identifier les neuf consommateurs potentiels de PostgreSQL.

## M03.2e — Santé de l’application complète

[Procédure et contrôles](health.fr.md) pour les 10 modules applicatifs, les 3 composants d’infrastructure et leurs 25 dépendances.

[Comparatif après déploiement](comparison.fr.md) · [Relevé des 37 opérations et des 31 relations](deployment.eshop.json). Le Designer Azure et Grafana couvrent les mêmes 13 composants et 25 dépendances.

## M03.3 — Pression mémoire en direct

[Recette illustrée et procédure](dynamic.fr.md) · [Mesures relevées](health.observed.json) · [Grafana intégré](grafana.memory.v2.json) · [Grafana portable](grafana.memory.json). Le Bicep de topologie seul ne préserve pas les signaux. Lire la procédure avant tout redéploiement.

## M03.4 — Propagation et retour au vert

[Essai illustré](propagation.fr.md) · [Observations](propagation.json). Les 15 entités sont revenues à Healthy après restauration à 80 %.

## M03.5 — Santé fonctionnelle du catalogue

[Recette, règles et sonde](catalog.fr.md) · [Observations](catalog.observed.json).

## M03.6 — Pilote métier

[Déploiement, recette et arrêt](business.fr.md) · [Signal KQL](business.kql) · [Grafana intégré](grafana.business.v2.json).

[Résultats du pilote et captures réelles](pilot.fr.md)

## M03.7 · Propagation métier

[Simulation, résultats et restauration](rehearsal.fr.md) · [Bicep](health.rehearsal.bicep)

## M03.8 · Cinq parcours clients

[Recette Azure et Grafana](journeys.fr.md) · [Bicep](health.journeys.bicep) · [Relevés](journeys.observed.json)

## M03.9 · Transactions synthétiques

[Procédure et interprétation des cinq preuves](transactions.fr.md) · [Contrôles Playwright](transactions.py)

[Résultats M03.9 et captures du pilote](results39.fr.md)

## M03.10 · Objectifs métier

[SLI, SLO et budgets par parcours](slo.fr.md) · [Politique proposée](slo.policy.json) · [Calcul hors ligne](slo.py)

## M03.11 · Pilotage des SLO

[Procédure et atelier](slo-operations.fr.md) · [Stockage](health.slo-store.bicep) · [Vues Azure et Grafana](health.slo.bicep)

## M03.12 · Risque de dépassement des SLO

[Procédure et décisions](burn.fr.md) · [Calcul des fenêtres](burn.py) · [KQL](burn.kql) · [Health Models, Grafana et alertes](health.burn.bicep)

## M03.13 · Investigation d’une alerte métier

[Guide et atelier](incident.fr.md) · [Dossier paiement](incident.payment.json) · [Corrélation locale](incident.py)

## M03.14 · Investigation supervisée avec Azure SRE Agent

[Recette réelle et preuves agrégées](sre.observed.fr.md) · [Prompt de revue](sre.review.fr.txt) · [Déploiement pilote](health.sre.bicep). Mode Review / Low, périmètre lab01, aucun raccordement automatique ni remédiation.

## M03.15 · Décision gouvernée

[Contrat, atelier et préparation du plan de réponse](decision.fr.md) · [Démonstrateur hors ligne](decision.py) · [Proposition paiement](decision.payment.json). Aucun exécuteur : même une disposition humaine acceptée ne donne aucun droit d'action.
