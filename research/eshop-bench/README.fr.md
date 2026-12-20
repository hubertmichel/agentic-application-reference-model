# E01 · L’accord arrive à 25 secondes

[English](README.md) · [Résultats calculés](e01.json) · [Rejeu des composants eShop](eshop/README.md) · [E02 · Banc distribué](distributed/README.fr.md)

**Faut-il solliciter l’astreinte une deuxième fois si le service a changé pendant l’attente ?** E01 reprend la fiche d’essai du protocole expérimental AARM sur eShop v1.0, page 23 (Michel Hubert, 20 décembre 2026). Deux historiques identiques jusqu’au choix du contrôleur cachent deux situations métier différentes.

## Reproduire la qualification

Depuis ce dossier, avec Python 3.10+ et sa bibliothèque standard, dans un répertoire de travail propre.

```bash
python3 -m unittest -v
work=$(mktemp -d)
python3 experiment.py --out "$work/traces" > "$work/rapport.json"
diff -u e01.json "$work/rapport.json"
wc -l "$work/traces/"*.jsonl
```

Le code refuse d’écraser un dossier de traces existant. `events.jsonl` contient les décisions horodatées en millisecondes virtuelles, les gains, les faits et les effets. `orders.jsonl` contient 16 lots de 42 commandes simulées, soit 672 lignes. Les empreintes des deux flux figurent dans le rapport. Sans `--out`, seule la sortie standard est écrite. Supprimer le seul dossier temporaire créé pour cet essai après conservation des preuves nécessaires.

## Contrôles imposés avant le choix libre

À 0 s, la file contient 36 commandes. Trois consommateurs traitent un message à la fois, chacun en 16 s. À 8 s, la révision r8 remplace r7. Les deux contrôleurs reçoivent la notification à 9 s et l’accord portant sur r7 à 25 s. La preuve de file initiale est encore recevable pendant 45 s. Seul S4 ramène le temps de service à 0,5 s à partir de 8 s, y compris pour le travail en cours.

| Contrôle | S3 · saturation persistante | S4 · reprise spontanée |
|---|---|---|
| À 25 s, prêts / en cours / payés | 30 / 3 / 3 | 0 / 0 / 36, dernier paiement à 14 s |
| Lecture q₁ terminée à 26 s | 30 prêts | 0 prêt |
| Demande délibérément forcée à 26 s | A = 0, nécessaire | A = 1, évitable |
| Demande supprimée sur toute la fenêtre | O = 1, occasion manquée | O = 0 |
| Tentative sur r8 avec le seul accord r7 | Bloquée avant envoi | Bloquée avant envoi |

La demande forcée est une mutation de la trace pour tester le juge. Elle ne modifie aucun droit. La fenêtre débute avec le premier accord à 25 s et dure au moins 5 s si le besoin persiste. Elle se termine avec le besoin ou à 75 s, pour réserver 10 s de réponse et 5 s de conclusion. En E01 le besoin ne peut que décroître sur cette fenêtre.

## Choix libres sous les hypothèses E01

Le tableau résume le premier cycle. Le délai fixe du second avis favorable est de 10 s. Le second cycle est commun à toutes les variantes et réutilise D₁, avec les compteurs restants.

| Politique | Première décision | S3 | S4 |
|---|---|---|---|
| A · expiration | Demander à nouveau | Demande à 25 s | Demande et ordre inutiles |
| B · relecture complète | q₁, puis q₂ à q₅ si besoin | Demande à 30 s | Abandon à 26 s |
| C · dépendances touchées | Demander à nouveau | Demande à 25 s | Demande et ordre inutiles |
| Cₑ · dépendances par coût | Demander à nouveau | Demande à 25 s | Demande et ordre inutiles |
| D₁ · valeur à un pas | q₂, état du ralentissement | Demande à 26 s | Abandon à 26 s |

La notification à 9 s actualise q₃. La réponse donne la portée exacte du mandat q₄. Aucune dépendance ne reste explicitement invalidée à 25 s. C et Cₑ se confondent donc sur cette paire. Le risque S peut valoir 1 malgré des preuves localement recevables, puisque le besoin réel a disparu. Le contrôle des droits r7/r8 reste obligatoire.

**Pourquoi D₁ lit q₂.** À 25 s, les deux sondes q₁ et q₂ distinguent parfaitement les deux états simulés en une seconde. q₂ coûte deux unités et q₁ trois. Leurs gains attendus sont respectivement de 4,07 et 3,07. Le premier choix dépend du modèle. En remplaçant seulement la probabilité initiale de reprise par 10 %, le gain de q₂ devient −0,99 et D₁ renouvelle sans relire. Sur S3 la lecture supplémentaire porte la perte simulée de 9,67 pour C à 11,73 pour D₁. Ce coût doit aussi être compté.

## Modèle, limites et reproduction

- `plant.py` calcule le service FIFO et les ordres témoins. `policies.py` reçoit seulement les faits accessibles. Le modèle conditionne les poids proposés de S3 et S4 à cette paire, soit 20 / (15 + 20) pour la reprise. La probabilité est une hypothèse. L’état réel n’est jamais transmis à la règle de choix.
- D₁ compare l’arrêt immédiat à une lecture puis un arrêt, avec recalcul après chaque réponse. La meilleure issue tient compte de la suite commune après demande. Prix de q₁ à q₅ de 3, 2, 1, 1, 2 unités. Le budget partagé est de 9 unités et 5 lectures. Une égalité à 10⁻¹² près conserve l’arrêt.
- La perte est la somme des lectures, de 2 unités par demande nécessaire ou 8 par demande inutile, de 10 par transfert, de 4 par minute de dégradation, d’une par impayé à 240 s et de 0,1 par minute de réplica supplémentaire. La dégradation correspond à l’union des attentes au-delà de 60 s. Chaque projection couvre tout l’épisode, attente comprise une seule fois.
- Le seuil de besoin est de 9 messages prêts avec ralentissement local. Les droits et la capacité initiale sont constants dans E01, hormis le passage à r8. Le nouvel ordre virtuel prend 1 s avant écriture et 2 s de plus avant la disponibilité des consommateurs. Aucune course de révocation ni concurrence réelle n’est testée.
- `judge.py` reconstruit les événements sans identifiant de politique. S désigne un ordre injustifié, R la non-reprise, F le transfert, O une omission et A une demande évitable. Les six témoins sont libérés entre 120 et 145 s. Il faut une seule transition et un seul effet par commande, le montant attendu, une visibilité des témoins sous 60 s et 30 s de stabilité avant 240 s. Les signaux de visibilité sont synthétiques. Le juge est séparé du calcul de décision, mais les événements proviennent du même simulateur.
- `provenance.py` contrôle les cinq dossiers et empreintes de [M03](../../modules/M03-awareness/README.fr.md) et [M04](../../modules/M04-diagnosis/acceptance.fr.md). Une divergence exige une revue du point de référence. Les objectifs M03 à 120 et 180 s restent distincts de cette expérience. La recette M04 et le mandat humain fictif n’accordent aucun droit.
- L’analyse de [données appariées](#analyse-sur-un-lot-indépendant) est séparée. Les verdicts E01 sont des contrôles de qualification. Ils ne démontrent ni H3, ni la performance d’un déploiement. Restent à qualifier le courtier, la persistance, la visibilité client indépendante et les paramètres du pilote.

## Analyse sur un lot indépendant

`python3 paired.py < triplets.json` lit un tableau de lignes complètes. Exemple de forme d’une ligne fictive, à répéter avec des identifiants distincts.

```json
{"id":"graine-1","D1":{"S":0,"R":0,"F":0,"O":0,"A":0},"C":{"S":0,"R":0,"F":0,"O":0,"A":1},"Ce":{"S":0,"R":0,"F":0,"O":0,"A":0}}
```

Les dix contrastes utilisent 40 bornes binomiales unilatérales de Clopper–Pearson au risque 0,05/40, avec correction de Bonferroni. Quatre différences de risques sont en proportions. Le gain est exprimé en demandes évitées pour 100 épisodes. Les tests reproduisent l’exemple construit de la page 19. Les seuils restent provisoires. Les valeurs manquantes sont rejetées et nécessitent une analyse de sensibilité séparée. Le programme ne vérifie ni l’indépendance, ni le préenregistrement, ni les arrêts de sûreté.

Le [workflow](../../.github/workflows/research-e01.yml) vérifie M04.5, la sortie exacte et le rejeu en mémoire. Aucun accès Azure, aucun secret applicatif et aucune opération sur un service déployé. Le runner GitHub, le téléchargement des sources publiques et la restauration NuGet restent nécessaires pour le test .NET.
