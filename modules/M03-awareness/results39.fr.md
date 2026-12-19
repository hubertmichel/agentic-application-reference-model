# M03.9 · Cinq commandes payées, un parcours dégradé

**Planete IT · Recette du 19 décembre 2026 · West Europe · lab01**

Les cinq commandes de démonstration sont apparues dans l’historique. Playwright a retrouvé le statut Paid pour chacune. Les cinq confirmations ont été observées après le seuil de dix secondes. Aucune opération bancaire n’a eu lieu.

## Preuves du navigateur

| Parcours | Réussis | Dans le délai | Seuil | Maximum observé |
|---|---:|---:|---:|---:|
| Catalogue | 5/5 | 5/5 | 2 s | 1,339 s |
| Connexion | 5/5 | 5/5 | 3 s | 2,158 s |
| Panier | 5/5 | 5/5 | 3 s | 1,335 s |
| Commande | 5/5 | 5/5 | 5 s | 1,189 s |
| Paiement fictif | 5/5 | 0/5 | 10 s | 157,502 s |

[Exécution GitHub Actions](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50533061323) · [Données agrégées](transactions.observed.json)

Le lot a été horodaté à 21 h 03 min 58 s, heure de Paris. La règle a accepté l’ingestion à 21 h 04 min 01 s. Ces 25 contrôles décrivent cinq passages successifs sur le même compte de démonstration. Ils ne mesurent pas la disponibilité mensuelle du service.

## Comment interpréter le résultat

Le délai maximal de 157,502 secondes inclut la fin des autres commandes, la consultation périodique de l’historique et le traitement asynchrone d’eShop. Il ne permet pas de mesurer la durée interne du simulateur de paiement. La grâce d’une minute configurée en amont justifie de réexaminer la cible de dix secondes. Le pilote conserve volontairement le seuil initial.

Pour une mesure plus précise, observer les transitions de chaque commande dès sa création et distinguer le délai de confirmation de commande du délai de règlement fictif. Utiliser un identifiant éphémère en mémoire et ne publier que les durées agrégées. Ne pas rejouer le paiement pour corriger un état orange.

## Journal d’activation

- La PR #31 a établi le modèle des cinq parcours. La PR #32 a ajouté le pilote et les vues de transactions. Les deux ont été fusionnées après contrôle.
- Le déploiement 20261219205348 a rencontré un conflit d’attribution sur la lecture. Le déploiement 20261219205651 a repris le rôle existant et appliqué la condition limitée aux deux tables.
- Le déploiement 20261219205947 a mis à jour en place les cinq entités et la définition Grafana. Avant le pilote, les cinq états étaient inconnus.
- Une seule exécution manuelle a eu lieu. Les cinq commandes fictives restent dans l’historique. Aucun déclencheur récurrent, aucune alerte et aucune propagation à la racine n’ont été ajoutés.

## Contrôle croisé

Une requête indépendante sur la seule seconde du lot a retrouvé exactement cinq lignes. Les compteurs et les maxima correspondent à la sortie du navigateur.

![Agrégats lus dans Log Analytics](screenshots/M039_Resultats.jpg)

Grafana a affiché les cinq états attendus à 21 h 08, heure de Paris. Les quatre premiers panneaux sont verts. Le dernier est orange, car les cinq confirmations ont été observées au-delà de dix secondes.

![Tableau privé des cinq parcours dans Azure Monitor avec Grafana](screenshots/M039_Grafana.jpg)

À 21 h 10 min 10 s, Health Models indiquait 19 entités saines et une dégradée. Les cinq états concordaient avec Grafana. La racine est restée verte grâce à l’impact Suppressed. Les treize signaux techniques étaient sains. Les instants de consultation des deux vues ne mesurent pas la latence exacte du pipeline.

![Graphe métier Azure Monitor. Seul le paiement fictif est orange.](screenshots/M039_Metier2.jpg)

**Fenêtre de validité.** Sans nouveau lot, les requêtes cessent de retourner cette mesure quinze minutes après son horodatage, soit vers 21 h 19. Le graphe peut refléter cette absence au cycle suivant. Les captures documentent l’exercice et ne décrivent pas une surveillance continue.

**Décision proposée.** Garder la cible de dix secondes comme référence historique. Pour le prochain essai, mesurer séparément l’attente volontaire, le traitement après validation du stock et le délai d’actualisation de l’historique avant de fixer une nouvelle cible.
