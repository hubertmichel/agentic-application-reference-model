# AARM — Plan de production pédagogique Planete IT

Auteur : Michel Hubert. Modules M00 à M10. Ce document définit les livrables attendus, pas des livrables déjà produits.

| Livrable | Format | Critère d’acceptation |
|---|---|---|
| Guide premium | DOCX/PDF | Prérequis, commandes, captures réelles, coûts, nettoyage |
| Présentation | PPTX 16:9 | Charte Planete IT bleu nuit/violet, schémas, messages lisibles |
| Script orateur | DOCX/Markdown | Notes slide par slide, durée indicative |
| Synopsis vidéo | Markdown | Accroche, storyboard, démonstration, conclusion |
| Tutoriel | Markdown FR/EN | Reproductible depuis une révision figée |
| Architecture | Mermaid et SVG | Flux, frontières de confiance, composants |
| Retour d’expérience | Markdown | Résultats, difficultés, corrections, limites |
| Kit de démonstration | Scripts et tests | Validation positive/négative, preuves et nettoyage |
| Communication | Markdown | Post LinkedIn, description YouTube, miniature à produire |

## Processus par module
1. Cadrer objectifs et architecture.
2. Développer sur branche, revue Copilot et CI.
3. Exécuter le scénario et collecter les preuves sans secrets.
4. Rédiger tutoriel et retour d’expérience.
5. Produire guide premium, slides, script et synopsis.
6. Vérifier cohérence FR/EN, lisibilité et reproductibilité.
7. Publier après validation humaine.

## Statut initial
M00 : fondations fusionnées, kit éditorial à produire. M01 : PR #2, déploiement et preuves en attente. M02–M10 : planifiés. Aucun support premium ou vidéo n’est déclaré terminé par ce document.

## Convention
Stocker les sources textuelles sous modules/<module>/editorial/ et les preuves expurgées sous evidence/. Associer chaque publication à la révision Git testée. Ne jamais présenter une capture simulée comme une preuve réelle. Aucun déploiement payant automatique.
