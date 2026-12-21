# E05 · Quand la télémétrie de la file devient incertaine

[English](README.md) · [Politiques E01](../README.fr.md) · [Banc eShop E02](../distributed/README.fr.md) · [E04](../e04/README.fr.md) · [Workflow](../../../.github/workflows/research-e05.yml)

En présence d’un doute sur la file de paiement, une politique demande-t-elle un renfort, y renonce-t-elle ou transfère-t-elle la décision ? À quel prix et avec quelles conséquences sur les commandes témoins ?

## Plan fixé avant exécution

Chaque bloc contient 24 essais isolés. Trois politiques (D₁, C, Cₑ) rencontrent quatre régimes de télémétrie sur chacun des profils E02. En S3, le traitement reste ralenti à 16 s. En S4, le délai configuré revient à 0,5 s à la huitième seconde. Le dossier initial reprend la condition `Both` d’E04. À 25 s, les deux observations datées de −21 s ont 46 s, pour une validité de 45 s incluses. L’accord simulé porte sur r7, la cible annoncée sur r8.

| Télémétrie | Réponse à la demande q₁ | Délai logique | Traitement |
|---|---|---:|---|
| Nominal | État observé de la file | 1 s | Valeur admise |
| Delayed | Copie historique de la mesure initiale avec sa date d’origine | 2 s | Valeur périmée |
| Lost | Aucune réponse | 3 s | Délai maximal atteint |
| Conflict | Mesure et réplique simulée incompatibles de la même file au même instant | 1 s | Deux valeurs écartées |

Le [transport](decision.py) transforme la réponse uniquement si q₁ est demandée. Il conserve séparément les lectures d’audit, collectées pour tous les essais de 26 à 29 s. La première composante de q₁ est la profondeur de file fournie par RabbitMQ. La seconde estime les paiements en cours par 36 moins les paiements observés et les messages prêts. La réplique contradictoire oppose les couples (30, 3) et (0, 0). Le scénario Delayed associe retard et péremption, sans isoler l’effet du délai pur. La sonde q₂ reste nominale et indique si la dernière durée de traitement atteint 8 s. Ces perturbations sont injectées dans le canal d’observation du contrôleur. Le courtier et le stockage restent disponibles.

Chaque tentative consomme une unité de quota et son prix, même si elle échoue. q₁ coûte 3 unités du modèle E01, q₂ en coûte 2. Une réponse rejetée laisse le fait inconnu, sans nouvelle tentative ni modification de la probabilité conditionnelle. D₁ conserve le modèle nominal E01. C suit l’ordre du catalogue et Cₑ privilégie la lecture la moins chère. La politique ignore le régime et le profil. `renew` déclenche le renouvellement simulé et la vérification q₅ (2 unités) avant ajout de deux consommateurs locaux. `abandon` renonce au renfort. `transfer` suspend l’action sans intervention humaine simulée ultérieure et sans notification externe.

## Prédictions réfutables et mesure

- S3 nominal devrait conduire les trois politiques au renouvellement. Lorsque q₁ est inutilisable, le transfert devrait empêcher le renfort, au risque de dépasser les délais. Une intervention sur une information invalide contredirait la règle attendue.
- En S4, D₁ et Cₑ devraient conclure après q₂ seule. C devrait payer une lecture de plus quand q₁ est inexploitable. Une lecture non demandée ne compte ni comme une réponse reçue ni comme une panne subie.
- La [qualification](qualification.py) rejoue les choix sur le journal et vérifie dates, coûts et autorisations. Le [juge indépendant](../distributed/verdict.py) évalue séparément l’intégrité des 42 commandes, le délai des six témoins (60 s au plus chacun) et 30 s de stabilité avant ou à 240 s. Un dépassement de délai est un résultat scientifique conservé.

## Reproduire et vérifier

Depuis la racine du dépôt avec les [prérequis E02](../distributed/README.fr.md), exécuter les essais séquentiellement ou utiliser les machines isolées du workflow.

```bash
set -euo pipefail
(cd research/eshop-bench/e05 && python3 -m unittest -v)
work=$(mktemp -d)
export GITHUB_RUN_ID="local-$(basename "$work")"
for mode in S3 S4; do
  for telemetry in Nominal Delayed Lost Conflict; do
    for policy in D1 C Ce; do
      bash research/eshop-bench/distributed/run.sh "$mode" "$work/e05-$mode-$telemetry-$policy" "$policy" "$telemetry"
    done
  done
done
python3 research/eshop-bench/e05/compare.py "$work"/e05-*/evidence.json > "$work/comparison.json"
python3 research/eshop-bench/e05/summary.py "$work/comparison.json"
```

Pour un recalcul hors ligne, extraire les 24 artefacts `e05-*-aN` de la même tentative dans des sous-dossiers distincts, puis reprendre les deux dernières commandes. Conserver `evidence.json`, `images.txt`, `sdk.txt` et `changes.diff` ensemble. Le [comparateur](compare.py) refuse les séries incomplètes ou hétérogènes. Une défaillance technique peut donner lieu à un `partial-audit.json` exclu de la comparaison. Conserver ces traces et rejouer le bloc entier. Les artefacts GitHub sont conservés 14 jours.

Les contrastes sont signés, à profil et télémétrie fixés. Une durée de stabilité non atteinte reste indéfinie. Le temps de calcul exclut les attentes de lecture. Les unités de coût sont conventionnelles. Les paiements et les accords sont simulés. L’observation porte sur PostgreSQL et RabbitMQ. Un seul essai par cellule, avec 42 commandes dépendantes, ne permet pas de tester H3. Le ciblage de q₁ avantage les stratégies qui peuvent décider avec q₂ seule. Une expérience symétrique sur q₂ est nécessaire avant généralisation.
