# M02.4 — Le catalogue s’affiche-t-il à temps ?

Planete IT • Michel Hubert • 19 décembre 2026 • Contoso Commerce / eShop

## Reproduire la référence Azure
Ouvrir [la capture](evidence/2026-12-19-baseline.json) et [le compte rendu](evidence/2026-12-19-recipe.fr.md). Fenêtre UTC du 19 décembre 2026 de 12 h 53 min 09 s à 13 h 53 min 09 s. Les trois séries de webapp comptent chacune douze points de cinq minutes. Conserver les agrégations de la source.

| Signal | Calcul sur 60 minutes | Interprétation |
|---|---|---|
| Requests | 275 / 60 = 4,58 requêtes/min | Moyenne du trafic reçu par webapp, toutes routes confondues |
| UsageNanoCores | 164 442 182 / 10⁹ = 0,16444 vCPU | Maximum observé, soit 32,89 % de 0,5 vCPU |
| WorkingSetBytes | 239 513 600 / 1 048 576 = 228,42 Mio | Maximum observé, soit 22,31 % de 1 Gio |
| Journaux du laboratoire | 3 069 lignes console et 0 ligne système | Deux comptages distincts. Aucune classification des erreurs |

Les pics peuvent survenir à des instants différents. Les allocations sont celles relevées dans [Grafana](evidence/2026-12-19-grafana.fr.md). L’état Running de 13 applications lors de cette consultation ne mesure aucune durée de disponibilité. La [carte](dependency-map.fr.md) décrit des relations possibles. Aucun parcours distribué n’a été observé.

## Contrat proposé pour une prochaine recette synthétique
Source attendue — un registre de départs du pilote navigateur et un résultat terminal par tentative. Périmètre — un navigateur, une région, une version et un jeu de données fixes. Regrouper par heure UTC de départ, début inclus et fin exclue. Attendre la clôture des tentatives avant de publier.

1. Lancer la navigation vers le catalogue depuis une session neuve. Démarrer le chronomètre monotone juste avant la navigation. Attribuer une clé locale unique par lancement. Les reprises réseau internes restent dans la même tentative.
2. Arrêter au premier affichage visible du produit témoin avec le prix attendu. Une page vide ou un produit erroné échoue même avec HTTP 200. À 10 000 ms, classer en expiration toute tentative inachevée.
3. Compter dans N tous les départs admissibles, erreurs et expirations comprises. Exclure les sondes techniques, le préchauffage identifié avant le test et les doublons. Rapprocher les départs et les résultats. En cas de perte de télémétrie, suspendre la publication et documenter le nombre manquant.
4. Si N vaut zéro, les deux indicateurs sont indéfinis. Conserver les effectifs et arrondir uniquement à l’affichage.

| Indicateur de niveau de service (SLI) | Numérateur | Dénominateur | Unité |
|---|---|---|---|
| Réussite fonctionnelle | R, affichages conformes avant expiration | N | % |
| Réussite rapide | V, affichages conformes en 2 000 ms ou moins | N | % |

Les seuils sont pédagogiques. Aucun objectif de niveau de service (SLO) n’est adopté. Ces ratios décrivent le pilote synthétique. Pour estimer un p95, il faudrait les durées individuelles ou une distribution adaptée et une règle explicite pour les expirations.

## Atelier hors ligne avec correction
Sur une heure fictive, 100 départs donnent 90 succès en 2 s ou moins, 6 succès plus lents, 2 erreurs et 2 expirations. R = 96 et V = 90. Les deux SLI valent respectivement 96 % et 90 %. Le rapport 90 / 96 = 93,75 % répond à une autre question, celle de la vitesse parmi les seuls succès. À exactement 2 s, le succès compte dans V.

## Décision de publication
Publier les agrégats historiques et le contrat. Laisser les deux SLI réels et le p95 à « non mesuré ». Avant toute collecte future, valider le coût, la durée et les droits, puis vérifier sur une tentative la corrélation entre navigateur et services. Conserver uniquement les agrégats expurgés. M02.5 exige une autorisation distincte puis la vérification de l’absence des ressources et le rapprochement du coût différé.
