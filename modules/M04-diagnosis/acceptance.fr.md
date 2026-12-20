# M04.5 — Recette de diagnostic et passage à M05

Planete IT · Michel Hubert · 20 décembre 2026

## Périmètre de la recette

Cas historique lab01, trial `m0312-fast-offset`, simulation d'alerte KQL du 19 décembre. La recette vérifie les artefacts versionnés, non l'état actuel d'Azure. Les empreintes canoniques lient des contenus, sans attester leur origine. La réponse Azure SRE Agent est une transcription opérateur, non une preuve d'identité ou d'audit complet. Le témoin synthétique est distinct par son rôle et sa provenance déclarée, pas nécessairement par son contenu.

| Étape | Critère | Résultat et réserve |
|---|---|---|
| M04.1 | Qualifier les hypothèses | 30 moyennes rapportées sur 6 composants ; deux hypothèses mémoire défavorisées, deux indéterminées |
| M04.2 | Préserver la provenance des traces | Aucun export historique ; 7 spans d'atelier synthétique, séparés |
| M04.3 | Double RCA | Causes technique et systémique non établies ; 5 constats et 3 propositions |
| M04.4 | Revue Azure SRE Agent | Une conversation Reader / Review, 9 contrôles de réponse ; audit indépendant absent |
| M04.5 | Reproductibilité et garde-fous | 6 sorties recalculées, 10 contrôles intégrés, 80 tests locaux |

## Atelier reproductible

Python 3.10+ sans dépendance, depuis ce répertoire :

    python3 -m unittest -v
    python3 acceptance.py > /tmp/aarm-m04-acceptance.json
    diff -u acceptance.payment.json /tmp/aarm-m04-acceptance.json

Le [rapport machine](acceptance.payment.json) doit afficher PASS_WITH_LIMITATIONS et un passage M05 limité à la conception et aux tests hors ligne. Une réponse observée alias du témoin synthétique (lien symbolique ou physique), une sortie versionnée altérée, une réponse demandant une action ou une provenance d'évaluation incohérente entraîne FAIL, HOLD et un code de sortie non nul. Une entrée structurellement invalide interrompt la génération. Utiliser uniquement des copies locales pour les tests négatifs. Ce rapport n'est ni un jeton ni une décision d'accès.

## Contrat de passage à M05

M05 implémentera une passerelle indépendante AACS avec refus par défaut : identité vérifiée, périmètre de ressource, opérations, validité, limites, preuves, anti-rejeu, vérification et rollback. Aucun niveau A3/A4 ni changement de service n'est autorisé par le diagnostic. Une approbation humaine ne remplace jamais les contrôles d'identité et de périmètre. M06 portera l'exécuteur borné.

Les travaux M05 hors ligne peuvent commencer après fusion de cette recette. Le pilote réel et la production restent non acceptés : traces/SLI indépendants, causes et impact, identité/audit agent, mesure NRHI, coût incrémental et nettoyage du pilote non clôturés. Reprendre I01–I03 comme backlog, non comme actions approuvées.

## Coûts et nettoyage

M04.5 ne déclenche aucun appel Azure, ne crée aucune ressource et ne modifie aucun droit. La recette Linux ne nécessite que Python ; consommation runner selon forfait. Supprimer le rapport temporaire et les copies locales après l'atelier. Préserver les preuves versionnées.

M04.4 : une seule conversation approuvée avec budget opératoire additionnel 5 EUR (plafond non garanti), 30 minutes maximum. Compteur actif 31,861142 AAU avant/après ; la nouvelle conversation n'était pas encore reflétée. Coût réel supplémentaire inconnu ; ni gratuité ni respect du budget démontrés. Aucune nouvelle mesure Azure dans cette recette. Le coût courant et la suppression du pilote existant restent à traiter séparément par l'opérateur, sur décision explicite ; ni arrêt ni retrait automatique. Voir [recette M04.4](sre.review.fr.md).

**Conclusion : recette pédagogique acceptable avec réserves. Pas de certification opérationnelle, pas d'autorisation de remédiation.**
