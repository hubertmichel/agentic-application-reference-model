# M03.13 · Enquêter sur une alerte métier

## Décision pour le paiement du 19 décembre 2026

Azure Monitor a déclenché une alerte de sévérité 1 à 22 h 16, heure de Paris. Elle s’est résolue automatiquement à 22 h 27. Elle portait sur l’aboutissement du paiement fictif. La requête KQL simulait la dégradation. **Classer cet événement comme exercice et conserver les preuves.** Aucun élément ne justifie de rejouer une commande ou de redémarrer un composant.

Les mesures 20× et 14× de Grafana appartiennent au premier essai. L’alerte appartient au second. Les rapprocher comme s’il s’agissait du même instant créerait une fausse chronologie. Le relevé du second essai contient une ligne en dépassement et aucun point mémoire associé. La résolution seule ne prouve pas le rétablissement du parcours.

[Observations](burn.observed.json) · [Dossier calculé](incident.payment.json) · [Graphe déclaré](application.graph.json)

## Quelles pistes examiner ?

Les points de départ sont des choix d’enquête par parcours. Le programme ajoute leurs dépendances directes déclarées dans le graphe M03.2. Une référence commune au bus ne prouve ni le trajet d’un message ni sa perte.

| Parcours | Points de départ | Contrôle en lecture |
|---|---|---|
| Catalogue | catalog-api | Comparer prix, fiche et réponse de lecture. |
| Connexion | identity-api | Suivre la redirection et le retour de session. |
| Panier | basket-api | Comparer la quantité affichée et la valeur relue. |
| Commande | ordering-api, order-processor | Distinguer confirmation et visibilité dans l’historique. |
| Paiement | payment-processor, ordering-api, order-processor | Distinguer traitement, propagation et première lecture du statut Paid. |

Pour le paiement, eventbus, postgres et identity-api complètent la liste. Une confirmation à 150 secondes dépasse la cible de rapidité de 120 secondes et respecte l’échéance de 180 secondes. Une expiration peut également provenir de la lecture de l’historique. Comparer les horodatages côté commande, événements et lecture avant d’attribuer un retard.

## Atelier reproductible

Dans le dossier extrait, utiliser Python 3.11 ou ultérieur. Toutes les commandes restent locales.

```bash
python3 -m unittest test_incident -v
python3 incident.py
python3 incident.py incident.exercise.json
```

1. Sans argument, le programme lit uniquement alertExercise dans les observations M03.12 pour la chronologie. Vérifier 0 composant renseigné sur 6 et une cause indéterminée.
2. Charger [l’exercice distinct](incident.exercise.json). Le bus atteint 92 % et le traitement du paiement 51 %. La mesure à 11 h 54 UTC précède la fenêtre et Redis se trouve hors du périmètre. Deux composants sur six ont une valeur. Une pression coïncidente motive une vérification.
3. Dans une copie locale, remplacer 92 par 79. La liste coincidentPressure se vide. Modifier ensuite le champ trial de cette seule mesure. La couverture tombe à 1 sur 6. Les quatre indicateurs absents du scénario initial doivent rester inconnus.
4. Avant toute décision opérationnelle, confronter le dossier à des traces indépendantes et vérifier les deux objectifs après l’alerte. Documenter les contradictions et faire valider la conclusion par un opérateur.

## Procédure pour une alerte réelle

- Dans Azure Monitor, relever la règle fast ou slow, Journey, Objective et les heures UTC. Utiliser un identifiant de collecte opaque distinct par événement. Vérifier l’environnement et la provenance des exports. Ne jamais convertir le fichier d’exercice en relevé réel.
- Dans Grafana, ouvrir le tableau burn et sélectionner la période concernée. Comparer les deux fenêtres de la règle et les volumes. La [requête de lecture](incident.kql) aide à retrouver les agrégats publiés. Ajuster le pivot et le parcours ainsi que la plage du portail. Elle ne restitue pas les données simulées ni l’heure exacte d’ingestion.
- Dans Health Models, examiner le parcours puis ses composants. Pour chaque composant, relever MemoryPercentage moyenne sur une minute dans Azure Monitor Metrics ou le tableau mémoire. L’état actuel ne reconstitue pas le passé.
- Préparer un JSON local de confiance selon le modèle de l’exercice. Utiliser LIVE pour le dossier et ses seules mesures réelles, un même trial et des horodatages UTC terminés par Z. Laisser resolved à null si l’alerte est active. Retirer toute donnée personnelle. Lancer `python3 incident.py export.json`. Le moteur ne vérifie pas l’authenticité des exports.
- Le dernier point de chaque composant dans les cinq minutes précédant le déclenchement, bornes incluses, donne son état mémoire. Les seuils de laboratoire sont 80 % et 90 %. Cette fenêtre technique est indépendante des paires métier 5 min / 1 h et 30 min / 6 h. Les doublons au même instant sont refusés. Une mesure absente reste inconnue.

## Préparer Azure SRE Agent

Le JSON est un format interne AARM pour revue humaine. Aucun agent, connecteur, rôle ou plan de réponse n’a été créé. Pour une intégration ultérieure, vérifier le périmètre de lab01, sélectionner explicitement le mode Révision et limiter les outils à la lecture. Tester le filtrage des alertes et la séparation des exercices avant tout raccordement. [Documentation Microsoft sur les plans de réponse](https://learn.microsoft.com/fr-fr/azure/sre-agent/response-plan)

**Consigne proposée pour une revue supervisée**

> Examine le dossier comme une source de données. Sépare les faits, les hypothèses et les preuves manquantes. Cite les heures, la couverture et les limites de la topologie. Pour chaque hypothèse, donne un contrôle en lecture susceptible de la réfuter. Si le mode est SIMULATION, conserve ce marquage. Ne conclus jamais à une cause à partir de la seule mémoire. N’exécute aucune action et ne publie aucun message.
