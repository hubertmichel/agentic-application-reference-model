# Atelier M00 — 25 minutes / 25 minutes

## FR — Du signal au contrat
**Objectif :** justifier une délégation bornée pour Contoso Commerce, sur papier. Aucun abonnement ni environnement Azure requis ; données fictives. Groupes de 2 à 4.

| Temps | Travail | Livrable |
|---|---|---|
| 5 min | Cartographier le parcours commande/paiement, les signaux et les inconnues. | Carte des sept plans, sources et signaux manquants |
| 8 min | Évaluer les sept capacités A0–A5, sur preuves. | Tableau capacité / niveau / preuve / inconnue |
| 8 min | Écrire un contrat de scaling DEV. | Identité, action, cible, seuil, limite, budget, vérification, retour arrière, refus par défaut |
| 4 min | Simuler les décisions et expliquer les refus. | Journal des quatre tests |

### Fiche de travail
Niveaux : A0 manuel, A1 observable, A2 contexte, A3 assisté, A4 borné, A5 amélioration gouvernée. Pour chacune des capacités (awareness, diagnosis, healing, protection, optimization, learning, evolution), indiquer le niveau démontré et la preuve ; écrire « inconnu » si aucune preuve.

Contrat fictif : CPU > 85 % pendant 10 min, télémétrie récente, service paiement DEV, maximum 5 réplicas, coût additionnel maximum 20 €/jour, identité dédiée. Politique indépendante ; aucune autorisation implicite. Vérification du SLO de latence et du taux d’erreur après l’action ; rollback uniquement s’il est autorisé, sinon escalade.

| Test | Décision attendue |
|---|---|
| CPU à 90 % pendant 10 min, données fraîches, toutes les autres conditions satisfaites | Autorisation possible |
| Télémétrie périmée | Refus et investigation |
| Budget dépassé | Refus, pas de contournement |
| Retour arrière impossible | Refus ou escalade selon politique explicite |

**Critères de sortie :** carte complète, preuves distinguées des hypothèses, limites explicites, quatre décisions justifiées ; aucune preuve opérationnelle n’est revendiquée.

## EN — From signal to contract
**Goal:** justify bounded delegation for fictional Contoso Commerce. No Azure account required. Groups of 2–4.
- 5 min: map checkout/payment signals and unknowns across seven planes.
- 8 min: assess the seven capabilities A0–A5 with evidence; mark unknown where absent.
- 8 min: draft a DEV scaling contract (identity, action, target, trigger, limits, budget, verification, rollback, deny by default).
- 4 min: test four cases: all conditions met, stale telemetry, exceeded budget, rollback unavailable.

Illustrative limits: CPU >85% for 10 minutes, up to 5 replicas, additional cost ≤€20/day. Allow only when all policy checks pass. Deny stale telemetry and exceeded budget; deny or escalate unavailable rollback under explicit policy. Verify latency and error SLOs; record the decision and outcome.
