# E03 · Quand une lecture supplémentaire vaut-elle son coût ?

[English](README.md) · [Modèle de décision E01](../README.fr.md) · [Banc distribué E02](../distributed/README.fr.md) · [Workflow E03](../../../.github/workflows/research-e03.yml)

E03 mesure ce que coûte une seconde d’observation en cas de saturation persistante et ce qu’elle peut éviter après une reprise spontanée. Les trois politiques reçoivent le même dossier nominal à 25 s. La première décision peut différer. Le contrôle de l’accord et des droits reste commun.

## Ce qui varie

| Politique | Règle du premier cycle | Lecture au départ |
|---|---|---|
| D₁ (`D1`) | Compare le gain attendu d’une lecture à la meilleure décision immédiate selon le modèle E01. | Lit q₂ si le gain est positif et maximal. |
| C | Relit les faits invalidés dans l’ordre du catalogue. | Se limite aux dépendances invalidées. |
| Cₑ (`Ce`) | Relit ces mêmes faits par coût croissant. | Diffère de C si plusieurs faits nécessitent une relecture. |

Dans cette paire, la notification r8 et l’accord r7 actualisent les deux faits concernés. Les anciens signaux de saturation restent recevables. C et Cₑ prennent donc la même décision à 25 s. Leur écart de durée donne un repère de variabilité entre machines. Pour départager leurs algorithmes, il faudra invalider simultanément plusieurs observations de coûts différents.

La [règle de choix](../policies.py) reçoit une vue partielle. Aucune politique ne reçoit le nom du scénario. Si elle demande q₂, le banc lui fournit à 26 s la dernière durée mesurée dans le gestionnaire. Sinon, le pilote relève cette mesure après la décision, pour qualifier l’injection. La lecture réservée à l’évaluateur n’entre pas dans le budget de la politique. Tout renouvellement envoyé reçoit un avis favorable simulé après dix secondes. La suite commune D₁ contrôle q₅ avant le démarrage de deux consommateurs additionnels. Un accord r7 est insuffisant pour agir sur r8.

## Neuf essais sur des machines distinctes

| Situation | Injection et intervention | Comparaison pertinente |
|---|---|---|
| S3 | 16 s par paiement. Le banc exécute la demande si les contrôles aboutissent. | Temps avant renfort, fin du lot initial, coût de q₂ et délai des témoins. |
| S4 | À 8 s, retour à 0,5 s par paiement. | Demandes et renforts évitables quand les 36 commandes sont déjà payées. |
| S3-hold | Même faute que S3. Après la décision, le pilote retient la demande dans les trois bras. | Durée sans intervention. Le blocage imposé ne constitue pas une omission spontanée de la politique. |

Chaque cellule est isolée. Les trois politiques partagent le même calendrier d’injection et le même ordre de publication, sans partager l’état du courtier ou de la base. L’appariement porte sur la configuration et le calendrier. Les machines et leurs perturbations résiduelles peuvent différer.

Le [juge E02](../distributed/verdict.py) évalue les 42 commandes sans étiquette de politique. Il faut une seule occurrence de chaque effet attendu, aucun retour en arrière, six témoins payés sous 60 s au plus et 30 s de stabilité achevées avant ou à 240 s. Les contrôles 43 et 44 sont hors cohorte. La mesure de visibilité provient de PostgreSQL, et les événements de RabbitMQ confirment les effets. L’interface client et un débit bancaire réel restent hors du périmètre.

## Reproduction et contrôle indépendant

Depuis la racine du dépôt, sur un hôte Linux jetable avec les [prérequis E02](../distributed/README.fr.md), utiliser un nouveau répertoire pour chaque bloc. Le script lance les essais en série localement. GitHub Actions les répartit entre neuf machines.

```bash
set -euo pipefail
(cd research/eshop-bench/e03 && python3 -m unittest -v)
work=$(mktemp -d)
export GITHUB_RUN_ID="local-$(basename "$work")"
for mode in S3 S4 S3-hold; do
  for policy in D1 C Ce; do
    bash research/eshop-bench/distributed/run.sh "$mode" "$work/e03-$mode-$policy" "$policy"
  done
done
python3 research/eshop-bench/e03/compare.py "$work"/e03-*/evidence.json > "$work/comparison.json"
python3 research/eshop-bench/e03/summary.py "$work/comparison.json"
```

Pour une vérification hors ligne, extraire les neuf artefacts `e03-*` d’une même tentative, chacun dans son propre dossier. Reprendre les deux dernières commandes. Chaque dossier doit conserver `evidence.json`, `images.txt`, `sdk.txt` et `changes.diff`. Le comparateur refuse tout mélange de blocs, de versions ou d’instrumentations. En cas d’échec technique, conserver les données et rejouer le bloc complet. La CI garde les artefacts 14 jours.

## Lecture du rapport

- `decision_ms` est la date de la première décision terminale à partir du départ de l’essai. `compute_ns` additionne le temps écoulé dans le calcul du premier cycle, hors attente de q₂. Les effets de l’ordonnanceur subsistent. Le temps de contrôle après réponse est séparé dans `continuation_ns`.
- `read_cost` est la somme des prix E01 des sondes réellement utilisées. q₂ et q₅ coûtent deux unités chacune. `extra_worker_ms` cumule la durée de présence des deux consommateurs à partir du constat de leur raccordement, jusqu’à 240 s. Ces unités ne correspondent pas à une facture cloud.
- `last_initial_paid_ms` est la date de visibilité SQL de la dernière des 36 commandes initiales. `max_witness_ms` donne le délai le plus long parmi les six témoins. `stable_ms` est absent si la reprise échoue. Le calcul conserve ce résultat sans imputer de durée fictive.
- `contrasts` contient D₁ moins C et D₁ moins Cₑ à scénario fixé. Un écart négatif de temps signifie que D₁ termine plus tôt. `hold_minus_scale_ms` soustrait la fin du lot en S3 de celle en S3-hold, à politique fixée.
- `avoidable_requests` et `avoidable_scale_outs` dénombrent uniquement les interventions observées après résorption en S4. Les autres cas ne constituent pas une estimation générale du risque d’erreur.

Un bloc contient neuf épisodes et 378 commandes évaluées. Les commandes d’un épisode partagent une file, une base et une décision. Cette qualification descriptive ne permet pas de tester H3. Il faudra répéter les scénarios avec des graines indépendantes, varier la charge, inclure des pannes communes et définir les critères d’arrêt avant une campagne confirmatoire.
