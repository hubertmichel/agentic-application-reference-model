# M04 · Journal du 19 décembre 2026

M04.0–M04.1 : premier contrat de diagnostic hors ligne, cohérent avec ROADMAP.md. Séparation du dossier M03.13 et de la synthèse M03.14, 6 composants et 30 moyennes rapportées, deux hypothèses mémoire défavorisées, deux hypothèses non établies, aucune cause ni impact vérifiés. Quinze tests locaux réussis. CI dédiée proposée, sans appel Azure. Aucune nouvelle ressource, aucun droit ni remédiation. Prochaine étape : chronologie distribuée indépendante.

## M04.2 · 19 décembre 2026

PR #40 fusionnée après trois workflows réussis. Chronologie historique M03.12 : aucun export de trace attesté, 0 span disponible, pas de conclusion. Atelier distinct : 7 spans fictifs, 4 traces, 3 parentages et 2 links, écarts de timestamp 59 650 et 600 ms, non des latences de file. Dix-huit tests locaux de chronologie réussis ; deux sorties reproductibles. [Guide et protocole](timeline.fr.md). Aucune requête, transaction, nouvelle ressource ou permission Azure.

## M04.3 · 19 décembre 2026

PR #41 fusionnée après correction Copilot : couples ressource/rôle privés, fenêtre basée sur le déclenchement, trial réservé et clés JSON uniques. 22 tests de chronologie. [Double RCA](rca.fr.md) : analyse causale technique non résolue, cinq constats systémiques non causaux, trois propositions NRHI avec critères d'acceptation et aucun droit d'action. 15 nouveaux tests, 52 tests M04 cumulés. Aucun appel Azure, gain d'autonomie non mesuré. M04.4 : recette supervisée Azure SRE Agent à autoriser séparément.

## M04.4 · 19 décembre 2026

PR #42 fusionnée après trois workflows réussis. Accord explicite pour une conversation supervisée, 30 minutes maximum, budget opératoire additionnel 5 EUR. Agent Reader / Review confirmé. Conversation AARM Double RCA Review vers 22:57 UTC, neuf contrôles JSON réussis. Pas de span outil visible, audit indépendant non attesté. 15 nouveaux tests hors ligne ; 67 tests M04 cumulés. Compteur actif 31,861142 AAU avant/après, chat non encore reflété, montant différé inconnu. Aucune nouvelle permission, requête de télémétrie ou remédiation. [Recette](sre.review.fr.md).

## M04.5 · 20 décembre 2026

PR #43 fusionnée après correction Copilot : chemin explicite obligatoire pour une transcription, témoin synthétique fourni interdit sous cette provenance ; trois nouveaux tests, 70 cumulés et trois workflows verts. Recette intégrée M04.5 : six sorties reproduites, dix contrôles, huit tests supplémentaires (78 cumulés). Passage pédagogique vers M05 hors ligne uniquement, pas de certification de production. Aucun appel Azure ; coût différé M04.4 et nettoyage du pilote non clôturés. [Recette](acceptance.fr.md).

Correction Copilot PR #44 : refus des alias de fichiers (lien symbolique ou physique) entre réponse observée et témoin synthétique, sans prétendre authentifier les contenus. Deux tests supplémentaires ; 80 cumulés.
