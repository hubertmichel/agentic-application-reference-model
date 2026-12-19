# M03.8 · Le client peut-il terminer sa commande ?

**Planete IT · Contoso Commerce · Azure Monitor Health Models et Grafana**

Un client peut voir le bon prix et ajouter un produit au panier, puis rester bloqué au paiement. Pour distinguer ces étapes, le modèle conserve le contrôle du catalogue et ajoute quatre branches indépendantes. Chaque branche lit son dernier lot de cinq tentatives sur quinze minutes.

## Résultats de lab01 · 19 décembre 2026

Le modèle est passé de **16 à 20 entités**. Le déploiement 20261219204125 a installé les quatre branches et le tableau privé aarm-m03-eshop-journeys-lab01. À 20 h 41 min 44 s, heure de Paris, les 16 états de référence étaient inchangés. Le paiement fictif rouge n’a pas remonté d’incident à la racine.

![Graphe du laboratoire avec quatre simulations et le catalogue sans mesure récente](screenshots/M038_BranchesB.jpg)

| Parcours | Health Models pendant l’essai | Grafana pendant l’essai | Après retrait |
|---|---|---|---|
| Catalogue réel sans lot récent | Unknown | Inconnu | Inconnu |
| Connexion simulée | Healthy | Sain | Inconnu |
| Panier simulé | Degraded | Dégradé | Inconnu |
| Commande simulée | Degraded | Dégradé | Inconnu |
| Paiement fictif simulé | Unhealthy | Indisponible | Inconnu |

![Valeurs chargées dans le tableau privé Azure Monitor avec Grafana](screenshots/M038_Panels.jpg)

Le déploiement 20261219204241 a rétabli le mode observe. À 20 h 43 min 16 s, les cinq états étaient inconnus dans les deux outils. Azure a confirmé sur le paiement l’impact Suppressed et l’absence de ligne. La racine, le parcours technique et les treize applications restaient sains. Les captures montrent les vues chargées pendant l’exercice. La vérification finale repose sur les [relevés horodatés](journeys.observed.json).

**Limite de la recette.** La simulation valide les calculs, la représentation et l’isolation des signaux. Aucun client ne s’est connecté pour cet exercice. Aucune commande, opération de paiement ou nouvelle visite du catalogue n’a été effectuée. Les quatre nouveaux signaux restent actifs sans producteur de mesures métier.

## Les cinq preuves à réunir

| Parcours | Critère de réussite | Délai cible | Priorité proposée |
|---|---|---:|---|
| Catalogue | Produit, prix et lien vers la fiche 99 conformes | 2 s | P2 |
| Connexion | Session établie pour le compte de test attendu | 3 s | P1 |
| Panier | Ajout, quantité et suppression vérifiés | 3 s | P2 |
| Commande | Confirmation et nouvelle entrée dans l’historique | 5 s | P1 |
| Paiement fictif | Acceptation par le simulateur reliée à la même commande | 10 s | P1 |

Les délais hors catalogue sont des hypothèses d’atelier. P1 invite à examiner en premier un blocage de la conversion. P2 signale un défaut du parcours à qualifier. Ces priorités ne déclenchent aucune alerte. Les cinq impacts restent isolés de la racine avec Suppressed.

## Lire le tableau de bord

![Exercice local dans Grafana avec des données de test](screenshots/grafana-journeys.png)

Dans la recette Grafana locale, les cinq valeurs sont simulées, catalogue compris. Dans le modèle Azure en mode simulate, le catalogue conserve sa requête réelle M03.6. Seuls les quatre nouveaux parcours lisent une ligne KQL temporaire, sans ingestion. Le préfixe SIM signale cette différence.

| Scénario de test | Réussites | Dans le délai et conformes | État attendu |
|---|---:|---:|---|
| Connexion | 5/5 | 5/5 | Sain |
| Panier | 4/5 | 4/5 | Dégradé |
| Commande | 5/5 | 4/5 | Dégradé |
| Paiement fictif | 0/5 | 0/5 | Indisponible |

Un lot complet est sain si les cinq contrôles respectent le délai. Avec au moins une réussite mais moins de cinq réussites rapides, le score vaut 1. Avec cinq échecs explicites, il vaut 2. Un paiement sans confirmation reste inconnu tant que son résultat ne peut pas être établi. Une commande confirmée ne permet pas de déduire le paiement.

**Exercice.** Le panier et la commande ont la même couleur. Quelle action entreprendre ? Pour le panier, comparer la quantité demandée à celle relue. Pour la commande, examiner la durée entre la confirmation et la visibilité dans l’historique. Une nouvelle soumission risquerait de créer un doublon.

## Frontière entre modèle et collecte

La table AarmCatalog_CL de M03.6 ne possède pas de colonne Journey. Les quatre requêtes utilisent column_ifexists et ignorent donc chaque ligne historique. Faute de données identifiées, le mode observe doit rester à Inconnu. La sonde catalogue existante reste inchangée. Le fichier journey_events.py valide des résultats anonymisés transmis par un banc d’essai. Il n’ouvre aucune session et ne publie rien.

Avant de connecter un producteur, isoler les lots du catalogue dans sa requête et dans tous ses tableaux, ou utiliser une table dédiée avec des droits limités. Ne jamais injecter les nouveaux lots dans la règle catalogue actuelle. Elle ignore Journey et la lecture M03.6 sélectionnerait le mauvais lot. Prévoir un compte de test dédié et des commandes fictives identifiables. Ne conserver ni jeton, ni identifiant client, ni coordonnées bancaires. Valider séparément la corrélation du simulateur de paiement.

## Déploiement et retour au mode observation

1. Dans le dossier du module, lancer `python3 journeys.py`, puis `python3 -m unittest test_journeys` et `az bicep build --file health.journeys.bicep`. Le modèle utilise les fichiers JSON générés. Les versions classiques Grafana sont fournies pour l’import. Pour une simulation classique, remplacer __START__ par un instant UTC avant l’import.
2. Dans lab01, vérifier le modèle de référence, les 16 entités, la table de M03.6, le nom du workspace et le paramètre d’authentification existant. En mode incrémental, contrôler les quatre entités, quatre relations, un tableau et sa définition. Aucun rôle supplémentaire.
3. Valider les deux phases avant toute activation autorisée. En phase simulate, préciser started en UTC. Lire le graphe en mode Latest et le tableau aarm-m03-eshop-journeys-lab01. Comparer les résultats aux quatre lignes ci-dessus et s’assurer que la racine ne change pas.
4. Redéployer en phase observe même si une vérification échoue. Après quinze minutes, les lignes simulées expirent mais les définitions doivent quand même être remises en observation. Vérifier la disparition de SIM, les impacts Suppressed et les états inconnus sans lot récent. Les signaux continuent à interroger le workspace toutes les cinq minutes après déploiement.
5. Conserver les heures UTC, les états et les captures sans identifiants. Le retour en observation conserve les ressources. Leur suppression est une opération distincte.

[Modèle Bicep](health.journeys.bicep) · [Contrats](journeys.json) · [Calcul des lots](journey_events.py) · [Tests](test_journeys.py)
