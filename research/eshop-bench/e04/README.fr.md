# E04 · Quel est le prix d’une information périmée ?

[English](README.md) · [Politiques E01](../README.fr.md) · [Banc eShop E02](../distributed/README.fr.md) · [E03](../e03/README.fr.md) · [Workflow](../../../.github/workflows/research-e04.yml)

Quand deux mesures expirent ensemble, C suit l’ordre du catalogue et Cₑ commence par la moins chère. D₁ évalue l’utilité d’une mesure supplémentaire, y compris si un fait reste recevable. E04 compare la séquence des lectures, leur prix dans le modèle et la décision obtenue à charge identique.

## Protocole fixé avant la mesure

Les 24 essais croisent deux perturbations (S3, ralentissement persistant de 16 s, et S4, retour à 0,5 s à 8 s), trois politiques (D₁, C, Cₑ) et les quatre configurations ci-dessous. À 25 s, l’accord simulé concerne r7 et la cible annoncée est r8. Les valeurs initiales restent identiques. Seule leur date logique varie, parmi 0 s et −21 s. À 25 s, leur âge est de 25 ou 46 secondes. La limite de validité est de 45 secondes incluses. Une date négative représente une observation historique simulée.

| Mesures expirées | Code | Première lecture prévue D₁ | C | Cₑ |
|---|---|---|---|---|
| Aucune | Fresh | q₂ | Renouvellement immédiat | Renouvellement immédiat |
| File | Q1 | q₁ | q₁ | q₁ |
| Durée du traitement | Q2 | q₂ | q₂ | q₂ |
| Les deux | Both | q₂ | q₁ | q₂ |

Les prédictions concernent ce modèle et ces paramètres. Dans Both/S4, la première lecture devrait suffire à renoncer au renfort. Le coût prévu est de trois unités pour C et deux pour Cₑ et D₁. Dans Both/S3, les deux observations devraient être nécessaires pour cinq unités, quel que soit leur ordre. Le contrôle ultérieur de permission q₅ coûte deux unités supplémentaires. Cette unité est un poids conventionnel. Elle ne mesure ni les euros ni la durée.

## Mesure et vérification

Le [pilote](trial.py) utilise le même banc E02 et le même second cycle E03. Une sonde demandée à 25 s reçoit sa réponse à 26 s. La deuxième, si nécessaire, répond à 27 s. Pour q₁, RabbitMQ donne le nombre de messages prêts. Le nombre de commandes restantes en cours est estimé par 36 moins les commandes payées en base et les messages prêts, sans arrivées intermédiaires. Cette estimation peut inclure des paiements en transit. q₂ indique si la dernière durée mesurée dans le gestionnaire atteint 8 secondes.

Le pilote observe les deux instants pour chaque essai. La politique reçoit uniquement les réponses demandées. Les mesures d’audit ne sont pas facturées au contrôleur. Le [contrôle technique](qualification.py) rejoue les choix sur ces réponses, vérifie les dates, les prix et les interventions. Il conserve les essais non conformes dans les artefacts. Le [juge E02](../distributed/verdict.py) évalue séparément les 42 commandes sans étiquette de politique. La reprise exige six témoins à 60 secondes au plus et 30 secondes de stabilité avant ou à 240 secondes.

## Reproduire le bloc

Utiliser les [prérequis E02](../distributed/README.fr.md) depuis la racine du dépôt. Les essais locaux sont séquentiels. La CI emploie des machines isolées.

```bash
set -euo pipefail
(cd research/eshop-bench/e04 && python3 -m unittest -v)
work=$(mktemp -d)
export GITHUB_RUN_ID="local-$(basename "$work")"
for mode in S3 S4; do
  for age in Fresh Q1 Q2 Both; do
    for policy in D1 C Ce; do
      bash research/eshop-bench/distributed/run.sh "$mode" "$work/e04-$mode-$age-$policy" "$policy" "$age"
    done
  done
done
python3 research/eshop-bench/e04/compare.py "$work"/e04-*/evidence.json > "$work/comparison.json"
python3 research/eshop-bench/e04/summary.py "$work/comparison.json"
```

Pour vérifier les données GitHub hors ligne, extraire les 24 artefacts `e04-*-aN` d’une même tentative N dans des sous-dossiers distincts. Le rapport `comparison-aN` et la clé `block` portent la même tentative. La valeur `plan.q5_ms` date le contrôle de permission effectivement exécuté. Si la collecte échoue, `partial-audit.json` conserve les points disponibles lorsque l’écriture reste possible. Ce fichier est exclu de la comparaison. Conserver `evidence.json`, `images.txt`, `sdk.txt` et `changes.diff` ensemble. Reprendre les deux dernières commandes. Le [comparateur](compare.py) refuse les séries incomplètes ou hétérogènes. Les contrastes sont des différences signées, à scénario et fraîcheur fixés. Le coût initial exclut q₅. Le temps de calcul exclut les attentes de lecture. En cas d’échec technique, conserver les traces et rejouer le bloc complet. Rétention GitHub de 14 jours.

Un seul épisode par cellule. Les 1 008 commandes sont dépendantes au sein de chaque essai. L’observation porte sur PostgreSQL et RabbitMQ. Les paiements, révisions et accords sont simulés. La visibilité côté client et H3 restent à tester.
