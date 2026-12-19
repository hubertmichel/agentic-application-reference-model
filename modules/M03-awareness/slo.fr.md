# M03.10 · Quand le client voit-il son paiement confirmé ?

**Planete IT · AARM · Contoso Commerce · 19 décembre 2026 · Proposition M03.10-draft-1**

## Cinq paiements confirmés, une durée encore incertaine

Dans [le pilote M03.9](results39.fr.md), les cinq commandes fictives ont atteint le statut **Paid**. La plus longue attente observée atteint **157,502 s**. Les cinq lectures dépassent 10 s. Entre zéro et quatre respectent 120 s. Les cinq respectent 180 s. Le maximum et le compteur à 10 s ne permettent pas de préciser cette fourchette.

Le [processeur de commandes](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/OrderProcessor/appsettings.json) prévoit une minute de grâce et une vérification toutes les 30 s. Playwright attend aussi la fin des cinq commandes avant de consulter l’historique toutes les cinq secondes. Le chronomètre part de la première apparition de chaque commande. La première lecture de Paid donne une borne haute du temps de visibilité, avec l’attente du lot. La boucle historique s’arrête après 180 s de scrutation collective.

Nous proposons de suivre séparément **la confirmation sous 180 s** et **la rapidité sous 120 s**. Ces seuils laissent une marge pour le traitement asynchrone et doivent être validés avec le métier. Le pilote ne mesure ni débit bancaire ni temps interne du prestataire.

## Dix objectifs pour cinq parcours

Un SLI mesure la part des départs admissibles dont la preuve attendue arrive dans le délai indiqué, borne incluse. Le SLO fixe la cible sur 28 jours glissants. Chaque ligne porte deux objectifs indépendants, avec le même dénominateur. Les budgets indiquent les écarts permis pour 10 000 départs de chaque parcours.

| Parcours | Départ et preuve de réussite | Aboutissement | Rapidité | Budgets respectifs |
|---|---|---:|---:|---:|
| Catalogue · P2 | Ouverture de la page → HTTP 200, montre 99, lien et prix de 199,99 USD conformes | 99,5 % ≤ 10 s | 98 % ≤ 2 s | 50 et 200 |
| Connexion · P1 | Clic de connexion → retour avec le compte attendu | 99,9 % ≤ 15 s | 99 % ≤ 3 s | 10 et 100 |
| Panier · P2 | Premier ajout au panier vide → quantité 2, total de 399,98 USD puis retrait vérifié | 99,5 % ≤ 30 s | 98 % ≤ 3 s | 50 et 200 |
| Commande · P1 | Soumission → une seule nouvelle commande à 199,99 USD dans l’historique | 99,9 % ≤ 30 s | 99 % ≤ 5 s | 10 et 100 |
| Paiement fictif · P1 | Première visibilité de cette commande → même ligne, même montant et Paid | 99,9 % ≤ 180 s | 99 % ≤ 120 s | 10 et 100 |

P1 privilégie l’accès au compte et l’engagement transactionnel. P2 couvre les étapes de consultation et de préparation. Ces cibles de travail portent uniquement sur les sondes synthétiques. Le produit doit confirmer la tolérance client et l’exploitation doit vérifier la faisabilité du volume avant adoption. Aucune cadence de commande ne découle de ces chiffres.

## Comment compter une tentative

- Enregistrer le départ avant l’action, avec une clé opaque par tentative et par parcours. Une nouvelle lecture ou un nouvel essai technique conserve la clé et le départ initial. Une étape jamais atteinte reste hors de son dénominateur. Afficher aussi les abandons en amont.
- Pour chaque paiement, suivre immédiatement la commande en parallèle des autres, sans la soumettre à nouveau. Mesurer le délai avec une horloge monotone. Conserver en mémoire le lien avec la commande, sans envoyer d’identifiant métier, de compte ou de cookie.
- Paid à 120 s satisfait les deux objectifs. À 150 s ou exactement 180 s, seul le budget de rapidité perd une unité. Après 180 s, ou en cas d’échec explicite, chacun perd une unité. Une confirmation tardive reste utile au diagnostic et ne répare pas le délai manqué.
- Si l’observation est continue jusqu’à l’échéance sans confirmation, classer en timeout. Si la sonde tombe ou si une preuve est perdue, classer en unknown et signaler le défaut de couverture. Un doublon de commande, un montant erroné ou un débit sans commande impose une investigation immédiate, quel que soit le budget.
- Mesurer séparément la chaîne complète au moyen d’une clé de session opaque reliant le premier départ au dernier résultat. Les ratios conditionnels des cinq parcours ne suffisent pas pour en déduire la fiabilité de bout en bout.

## Quand publier un résultat

Clôturer chaque jour à minuit UTC les 28 jours précédents, départ inclus à gauche et exclu à droite. Attendre au moins trois minutes après la clôture et la fin de la collecte. Rattacher chaque résultat au jour de départ. Réconcilier les clés avec un registre indépendant avant export. Le calculateur vérifie les totaux attendus par parcours et refuse les doublons. Un total seul ne détecte pas deux clés interverties.

Exiger un départ chaque jour, aucune observation inconnue et un budget théorique d’au moins une erreur entière par indicateur. Les minima sont de 1 000 et 100 départs en P1, de 200 et 50 en P2, dans l’ordre du tableau. Ce seuil de lisibilité ne garantit aucune précision statistique. Si une condition manque, afficher **données insuffisantes** et conserver les anomalies connues pour investigation.

Dans Azure Monitor Health Models et Grafana, le dernier lot reste évalué sur quinze minutes avec le seuil historique de 10 s. Lors de la recette, le paiement était dégradé et la racine isolée restait saine. Le [lot agrégé](transactions.observed.json) ne fournit ni les durées individuelles ni les départs interrompus avant publication. Prévoir dans Grafana une vue distincte sur 28 jours avec volumes, couverture, inconnus, SLI, cible et solde. Garder la propagation à la racine désactivée pendant la calibration.

## Lire le budget d’erreur

Pour N départs, G preuves conformes et une cible T exprimée en fraction, le SLI vaut G / N. Le budget théorique vaut N × (1 − T). Le solde entier est la partie entière du budget moins les N − G écarts. La consommation divise les écarts par le budget théorique sans arrondi préalable. Un solde négatif indique un dépassement. À 100 % de consommation, la cible est encore atteinte.

**Exercice fictif.** Sur 10 000 paiements, 8 expirent et 72 autres aboutissent entre plus de 120 s et 180 s inclus. Les 9 992 confirmations donnent 99,92 % et laissent 2 écarts sur 10. Les 9 920 confirmations rapides donnent 99,20 % et laissent 20 écarts sur 100. Les deux budgets ont consommé 80 %. Additionner les deux décomptes compterait deux fois les 8 expirations.

## Décisions proposées

| Consommation par objectif | Décision |
|---|---|
| Moins de 50 % | L’exploitation suit les écarts et la couverture. |
| De 50 % à moins de 80 % | Le responsable du parcours examine les retards et les changements récents. |
| De 80 % à moins de 100 % | Produit et SRE priorisent un correctif et revoient les changements à risque. |
| 100 % et au-delà | Suspendre les changements risqués du parcours, sauf sécurité et rétablissement. Reprendre après correction vérifiée et retour sous 100 % sur la fenêtre glissante. |

Pour le paiement, vérifier d’abord les horodatages du navigateur, puis la période de grâce, la file, le traitement et la mise à jour de l’historique. Une violation d’intégrité prime sur ces paliers. Toute nouvelle cible doit être versionnée et évaluée sur une cohorte distincte.

## Reproduire hors ligne

Depuis le dossier du module ou la racine du ZIP, utiliser Python 3.11 ou ultérieur. La première commande relit les preuves historiques. Les suivantes produisent uniquement des données fictives et vérifient les calculs.

```bash
python3 slo.py
python3 slo_demo.py > demo.json
python3 slo.py --ledger demo.json --end 2026-12-19T00:00:00Z
python3 -m unittest test_slo -v
```

Le [registre de démonstration](slo_demo.py) décrit le contrat JSON. Fournir version, asOf avec décalage UTC, expected par parcours et starts. Chaque entrée contient journey, attempt, started, outcome et ms. Les états acceptés sont success, failure, timeout et unknown. La durée entière en millisecondes est obligatoire pour success. Un résultat null laisse le verdict ouvert. La démonstration couvre uniquement le paiement.

[Politique versionnée](slo.policy.json) · [Calculateur](slo.py) · [Tests](test_slo.py) · [Exécution M03.9](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50533061323) · [Exemple de politique du SRE Workbook](https://sre.google/workbook/error-budget-policy/)
