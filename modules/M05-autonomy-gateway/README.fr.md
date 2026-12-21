# M05.1 — Contrat d'autonomie AACS

Planete IT · Michel Hubert · [English](README.md) · [Journal](journal.md) · 20 décembre 2026

**L'agent recommande, la passerelle autorise, l'exécuteur agit.** M04 a produit un dossier pédagogique non autorisant. M05.1 définit un contrat déclaratif avant de construire le moteur indépendant M05.2. Aucun contrat A3/A4 actif, ni autorisation de remédiation.

## Structure du profil v0.1

| Section | Sémantique |
|---|---|
| Identité | Couple émetteur/sujet exact, fictif dans ce profil ; approbateurs distincts du principal |
| Grants | Liste de couples ressource/opération exacts, pas de wildcard ni produit cartésien |
| Validité | Fenêtre UTC [notBefore, notAfter), 24 h maximum ; l'heure courante sera appréciée par le moteur |
| Limites | Nombre cumulé d'opérations, durée maximale par opération, coût estimé cumulé en centimes EUR ; les valeurs ne sont pas un plafond garanti par Azure |
| Preuves | Identité, diagnostic indépendant, état de la ressource, estimation du coût et approbation humaine |
| Approbation | Obligatoire et distincte de l'agent ; ne peut remplacer les autres contrôles |
| Anti-rejeu | Demande à identifiant unique à consommation unique ; stockage atomique à implémenter |
| Vérification | Contrôle indépendant de santé et SLI après action |
| Retour arrière | Ici arrêt et escalade si dégradation : redémarrer n'est pas réversible, ce n'est pas un rollback technique |

[Contrat synthétique](contract.synthetic.json) : une seule ressource fictive et opération déclarée RESTART_COMPONENT, un maximum d'une opération, 300 s, 100 centimes EUR estimés, fenêtre fixe d'atelier. Ces limites sont des choix pédagogiques et ne permettent aucune opération Azure. Un contrat sans grants est également valide et reste DENY. Le profil de laboratoire limite les valeurs à 10 opérations, 3600 s et 1000 centimes ; 16 couples et 16 approbateurs au maximum, sans prétention de généralité.

## Recette reproductible

Python 3.10+ sans dépendance, depuis ce répertoire :

    python3 -m unittest -v
    python3 contract.py > /tmp/aarm-aacs-inspection.json
    diff -u inspection.synthetic.json /tmp/aarm-aacs-inspection.json

31 tests locaux : refus des clés inconnues, schémas nouveaux, identité externe, auto-approbation, wildcard, opération inconnue, doublons, limites invalides, preuve manquante, absence de vérification ou de traitement d'échec, fenêtre invalide, anti-rejeu absent, JSON ambigu. Un contrat valide est seulement une déclaration cohérente ; le [rapport](inspection.synthetic.json) conserve DENY, executionAuthorized=false et allowedActions=[].

Atelier : modifier une copie du contrat (defaultDecision ALLOW, ressource *, approbateur égal à l'agent), relancer `python3 contract.py --contract /chemin/copie.json` et constater le refus de validation. Les fichiers versionnés restent intacts.

## Frontières et suite

Aucune identité authentifiée, preuve vérifiée, fenêtre évaluée à l'heure courante, politique chargée depuis une source de confiance, signature, approbation effective, réservation de budget, consommation atomique d'un identifiant, ni vérification/rollback réellement effectués. SHA-256 lie un contenu canonique, ne signe pas le contrat. Les déclarations sont considérées non fiables jusqu'à contrôle indépendant. M05.2 construira un évaluateur hors ligne, M05.3 vérifiera les frontières d'identité/périmètre, M05.4 les approbations, limites et anti-rejeu, M05.5 la recette. M06 portera l'exécuteur gouverné ; toute opération réelle nécessite une autorisation distincte.

Coûts : aucun appel Azure, aucun changement de ressource/droit, aucune nouvelle conversation. Seul le temps runner dépend du forfait GitHub. Supprimer la copie de travail et le rapport temporaire ; préserver les fixtures. Les coûts différés et le nettoyage du pilote SRE existant restent ouverts.
