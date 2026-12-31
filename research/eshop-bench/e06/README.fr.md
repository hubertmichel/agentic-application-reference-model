# E06 · Que se passe-t-il quand la mesure la moins chère manque ?

[English](README.md) · [E05](../e05/README.fr.md) · [Banc distribué](../distributed/README.fr.md) · [Workflow](../../../.github/workflows/research-e06.yml)

Dans E05, q₂ indique si le traitement d’un paiement dure au moins 8 s. Cette lecture reste disponible et coûte deux unités. La lecture q₁ de la file coûte trois unités et peut échouer. E06 intervertit **seulement la sonde perturbée**. La file reste observable. Les politiques ignorent le régime assigné. L’objectif est de déterminer si le classement en coût change lorsque la source choisie en premier par D₁ et Cₑ devient incertaine.

## Protocole et prédictions avant exécution

Le bloc croise trois politiques, deux profils de paiement et quatre régimes, soit 24 machines éphémères. En S3, le ralentissement persiste à 16 s. En S4, le temps de traitement configuré retrouve sa valeur de 0,5 s à 8 s. À 25 s, les deux observations âgées de 46 s ont expiré (limite de 45 s). L’accord simulé porte sur r7 alors que la révision annoncée est r8.

| Régime | Livraison de q₂ si demandée | Délai logique |
|---|---|---:|
| Nominal | Indicateur réel de lenteur du dernier traitement mesuré | 1 s |
| Delayed | Copie historique « lent » datée de −21 s, donc périmée | 2 s |
| Lost | Aucune réponse à l’échéance | 3 s |
| Conflict | Indicateur courant et son contraire simulé, au même instant | 1 s |

La [perturbation](decision.py) intervient à la livraison au contrôleur. Le pilote conserve les audits intacts de 26 à 29 s. Chaque tentative décompte une lecture et son prix. Une mesure rejetée laisse le fait inconnu, sans nouvelle tentative ni révision de la croyance. Un rejet ne prouve pas que le traitement est lent. « Non sollicitée » est une catégorie distincte. Delayed couple retard et péremption, sans isoler le retard pur.

- **S3.** Les trois politiques devraient redemander l’accord en régime nominal et ajouter deux consommateurs après contrôle q₅ (deux unités supplémentaires). Sans q₂ recevable, elles devraient transférer la décision en conservant trois consommateurs. Le transfert est simulé, sans alerte externe ni intervention humaine ultérieure.
- **S4.** C devrait constater directement que la file est vide pour trois unités. D₁ et Cₑ devraient dépenser deux unités si q₂ est valide, cinq si elles doivent aussi consulter q₁. Un renfort ou une autre séquence de lecture contredirait ces prédictions.
- **Mesure.** Le [pilote commun](../e05/trial.py) exécute la politique E01 inchangée. Le [rejeu](../e05/qualification.py) vérifie séparément les lectures et permissions. Le [juge E02](../distributed/verdict.py) contrôle les 42 commandes sans étiquette de politique. La reprise requiert l’intégrité, six témoins à 60 s au plus et 30 s de stabilité achevées avant ou à 240 s. Une non-reprise reste un résultat exploitable.

## Sensibilité théorique distincte du bloc eShop

Le [calcul exact](sensitivity.py) considère 126 lignes de paramètres. Pour chaque cible (q₁ ou q₂), on varie sa probabilité de réponse exploitable r et les deux prix (1, 2 ou 3). L’autre sonde répond toujours. Les deux cibles coïncident à r = 1. Les probabilités sont des hypothèses et ne sont pas estimées à partir des 24 essais.

Dans le dossier initial E01, une sonde seule peut mettre fin à la décision en S4 et éviter une pénalité de transfert de 10. En S3 elle ne suffit pas à autoriser le renfort. Avec la probabilité initiale 4/7 de S4, le gain nominal à un pas vaut 40/7 − cᵢ. D₁ et Cₑ choisissent donc le plus petit prix, à égalité q₁. La variante analytique informée du taux de réponse utilise rᵢ × 40/7 − cᵢ. Elle ne pilote aucun essai. La probabilité est supposée indépendante du profil.

Le coût de lecture attendu **conditionnel à S4** est cᵢ + (1 − rᵢ)cⱼ en commençant par i. À prix E01 avec q₁ fiable, lire q₂ d’abord coûte 2 + 3(1 − r₂), contre 3 pour q₁. L’égalité a lieu à r₂ = 2/3. Le score à un pas de la variante informée, lui, change de choix à 33/40. Ces critères différents permettent de rechercher un contre-exemple à une supériorité systématique.

## Reproduction

Depuis la racine du dépôt, avec les [prérequis E02](../distributed/README.fr.md), lancer les essais en série ou utiliser le workflow isolé.

```bash
set -euo pipefail
(cd research/eshop-bench/e06 && python3 -m unittest -v)
work=$(mktemp -d)
export GITHUB_RUN_ID="local-$(basename "$work")"
for mode in S3 S4; do
  for telemetry in Nominal Delayed Lost Conflict; do
    for policy in D1 C Ce; do
      bash research/eshop-bench/distributed/run.sh "$mode" "$work/e06-$mode-$telemetry-$policy" "$policy" "$telemetry" q2
    done
  done
done
python3 research/eshop-bench/e06/compare.py "$work"/e06-*/evidence.json > "$work/comparison.json"
python3 research/eshop-bench/e06/summary.py "$work/comparison.json"
python3 research/eshop-bench/e06/sensitivity.py > "$work/sensitivity.csv"
```

Le cinquième argument `q2` sélectionne E06. Sans lui, un régime de télémétrie lance E05. Pour le recalcul hors ligne, extraire les 24 artefacts `e06-*-aN` d’une même tentative dans des sous-dossiers distincts. Conserver `evidence.json`, `images.txt`, `sdk.txt` et `changes.diff` ensemble. Reprendre les trois dernières commandes. Les contrastes sont signés à profil et télémétrie constants. Conserver les traces techniques incomplètes et rejouer le bloc entier si nécessaire. Les artefacts GitHub sont conservés 14 jours.

Un seul épisode par cellule, des commandes dépendantes, des paiements simulés et des mesures en base. Les écarts E05–E06 sont descriptifs. La visibilité côté client et H3 restent à tester.
