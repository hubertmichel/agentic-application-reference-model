# M04.0–M04.1 — Diagnostic fondé sur les preuves

Planete IT · Michel Hubert · [English](README.md) · [Journal](journal.md)

## Objectif

M03 détecte, décrit et prépare une décision. M04 confronte les hypothèses à des preuves contextualisées avant de transmettre une proposition à M05 (passerelle d'autonomie). M06 traitera la remédiation gouvernée. Aucun niveau A3/A4 n'est certifié par cet atelier.

## Cas réel d'investigation, signal simulé

Le 19 décembre 2026, l'alerte d'aboutissement du paiement a été déclenchée par l'exercice M03.12, pas par un incident client démontré. M03.14 a interrogé les six Container Apps et rapporté 30 moyennes mémoire. Il n'a pas obtenu l'accès Log Analytics. Le dossier [incident M03.13](../M03-awareness/incident.payment.json) conserve sa couverture initiale 0/6. M04 ajoute un [relevé de synthèse](evidence.payment.json) distinct, lié à l'empreinte du dossier ; ce n'est pas un export brut vérifié ni une mesure simulée de mémoire.

| Hypothèse réfutable | Résultat M04.1 | Contrôle indépendant à prévoir |
|---|---|---|
| Pression mémoire payment-processor | Défavorisée par les moyennes rapportées (max. 4 %) | Mémoire et latence réelle de traitement |
| Pression mémoire order-processor | Défavorisée (max. 6 %) | Mémoire et délai de consommation |
| Retard du bus | Preuve insuffisante | Corrélation des événements |
| Persistance lente | Preuve insuffisante | Latence DB et statut de commande |

L'absence de point au moment exact de l'alerte, à 21:16 UTC, est conservée. Les 5 buckets par composant sont 21:11 à 21:15 UTC. Un maximum de moyennes par minute ne mesure pas une pointe intra-minute. Le seuil 80 % est repris du laboratoire M03, pas une limite universelle de performance. Un dépassement n'est qu'une coïncidence candidate. Une lecture de la définition de règle n'est pas celle de l'instance d'alerte.

## Contrat et atelier

**Principe :** un dossier de diagnostic transporte une provenance, des hypothèses et des inconnues. L'empreinte SHA-256 lie les entrées mais ne prouve ni leur authenticité ni l'identité de l'opérateur. Les données doivent être vérifiées hors du moteur. La source autorisée à ce stade est uniquement la synthèse rapportée par Azure SRE Agent ; ne pas inventer d'export brut ou de trace.

Depuis ce dossier, Python 3.10+ sans dépendance :

    python3 diagnosis.py
    python3 -m unittest -v

Le résultat doit correspondre à [diagnosis.payment.json](diagnosis.payment.json). Le cas SIMULATION conserve EXERCISE et CLASSIFY_EXERCISE. Le cas LIVE reste UNVERIFIED_LIVE et HOLD_FOR_MORE_EVIDENCE. Aucun des cas ne renseigne rootCause ou customerImpact, ni n'autorise une action. Les seuls contrôles proposés sont descriptifs.

Sur une copie locale du relevé : retirer payment-processor, constater l'hypothèse insuffisamment couverte ; relever le maximum à 91 %, constater une pression coïncidente, sans cause établie ; modifier le trial, la fenêtre, le mode ou le périmètre, vérifier le refus. Ne jamais modifier les preuves versionnées pour un exercice.

## Architecture cible

1. M03 — signal, contexte et décision initiale.
2. M04 — dossier de preuve, hypothèses réfutables, comparaison et qualification des inconnues.
3. M05 — contrôle indépendant AACS : identité, périmètre, action, durée, budget, anti-rejeu.
4. M06 — exécuteur borné, préconditions, rollback, vérification post-action et audit.

Les contrôles M05/M06 ne sont pas implémentés ici. La sortie M04 est destinée à l'opérateur, non à un exécuteur.

## Suite

- M04.2 : collecte de traces et chronologie distribuée à partir d'une source indépendante, avec un essai isolé approuvé.
- M04.3 : comparaison d'hypothèses et double RCA technique/systémique, preuve de réfutation et limites.
- M04.4 : intégration supervisée Azure SRE Agent et validation de la qualité des preuves, sans élargir le périmètre par défaut.
- M04.5 : recette pédagogique et contrat de passage à M05.

## Coût et nettoyage

Zéro appel Azure, zéro nouvelle ressource, aucune modification du pilote. Seul le temps du runner GitHub dépend du forfait. Les copies locales peuvent être supprimées ; conserver les preuves historiques. Le coût courant de l'agent M03.14 et son retrait restent traités dans [sa recette](../M03-awareness/sre.observed.fr.md). Toute future collecte active exige une vérification du budget et un accord distinct sur la fenêtre et les droits.

## M04.2 — Chronologie distribuée

[Atelier, traces et collecte indépendante](timeline.fr.md) · [Dossier historique sans export](timeline.historical.json) · [Scénario synthétique](timeline.synthetic.json) · [Gabarit KQL privé](timeline.capture.kql). Le pilote historique n'a aucune trace attestée ; l'atelier contient sept spans inventés et ne peut pas être rattaché à cet incident.

## M04.3 — Double RCA technique et systémique

[Guide et backlog NRHI](rca.fr.md) · [Dossier reproductible](rca.payment.json) · [Moteur hors ligne](rca.py). Cause réelle non établie, cinq constats de preuve/gouvernance, trois améliorations proposées avec critères d'acceptation. Le refus de droits est un garde-fou, pas une défaillance.

## M04.4 — Intégration supervisée Azure SRE Agent

[Recette réelle et limites](sre.review.fr.md) · [Prompt](sre.review.prompt.fr.txt) · [Réponse observée](sre.review.observed.json) · [Évaluation](sre.assessment.observed.json). Une conversation Reader / Review, neuf contrôles de réponse réussis ; pas de nouvel accès, ni écriture, ni requête de télémétrie. Facturation active différée, montant non établi.

## M04.5 — Recette finale et passage à M05

[Guide de recette](acceptance.fr.md) · [Rapport machine](acceptance.payment.json). `python3 acceptance.py` recalcule les six sorties et contrôle dix invariants. Recette pédagogique avec réserves, passage à M05 hors ligne après fusion, aucune autorisation d'exécution. Preuves indépendantes, coût de session et nettoyage du pilote non clôturés.
