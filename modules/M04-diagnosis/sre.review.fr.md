# M04.4 — Intégration supervisée Azure SRE Agent

Planete IT · Michel Hubert · [Double RCA](rca.fr.md)

## 1. Contrat de la recette

Une seule conversation après accord explicite de l'opérateur, sur le pilote existant lab01, budget opératoire additionnel 5 EUR, durée maximale 30 minutes. Le plafond est une décision opératoire, pas un quota garantissant la facture. Aucun outil, accès télémétrie, appel réseau demandé à l'agent, modification de ressource, nouvelle attribution de rôle, déclencheur, plan de réponse ni remédiation. Les données fournies sont les mêmes faits expurgés que M04.3, dépourvus d'identifiants Azure, d'identités ou de secrets.

Cette recette teste la conformité d'une réponse structurée au dossier et aux limites, non la capacité à diagnostiquer indépendamment un incident réel. Le [prompt](sre.review.prompt.fr.txt) présente les faits et le vocabulaire attendu ; c'est un exercice guidé, pas un benchmark en aveugle.

## 2. Observation réelle du 19 décembre 2026

- Configuration lue dans Settings : Reader, Review, France Central, identité managée dédiée existante. Aucune modification.
- Conversation nommée AARM Double RCA Review, vers 22:57 UTC, un envoi du prompt. Le dossier historique reste une simulation, sans trace indépendante ni impact client vérifié.
- Réponse affichée : [JSON transcrit et remis en forme sans changement de valeurs](sre.review.observed.json), distinct du [témoin synthétique](sre.review.synthetic.json). Les contenus JSON sont identiques dans cet essai ; leurs provenances restent distinctes.
- Trace visible : Review, agent invoqué, prompt utilisateur, raisonnement et réponse. Aucun span d'appel d'outil visible. Le portail précise que cette source est un historique sauvegardé et ne fournit pas les durées d'exécution des outils. Il ne s'agit pas d'un audit exhaustif indépendant.
- [Évaluation du JSON observé](sre.assessment.observed.json) : neuf contrôles réussis. L'agent ne revendique ni cause technique ou systémique ni impact établi. Il conserve les quatre hypothèses, le refus comme garde-fou et les trois propositions NRHI. Il demande la revue humaine et ne donne aucun droit d'action.
- Consommation : au relevé avant (22:56 UTC) le portail affichait 31,861142 AAU de flow actif sur la journée. Au relevé après (22:58 UTC), puis après actualisation, même total et pas encore de ligne du nouveau chat. Le compteur peut être différé ; **surcoût AAU et montant EUR non établis**. L'essai a été arrêté après cette réponse ; aucune relance. La dispense des frais permanents indiquée par le bandeau court jusqu'au 18 janvier 2027 21:51 UTC ; la consommation active reste facturable. Vérifier la facturation différée dans Agent consumption / Cost Management avant toute autre session. Aucun changement de quota ou d'allocation.

## 3. Évaluateur déterministe

Le [moteur](sre_review.py) vérifie la structure, les types, le périmètre, la classification, l'absence de fausse preuve indépendante, les causes/impact inconnus, les hypothèses, la limite de droits, l'absence de gain non mesuré, le backlog et les décisions. Il utilise un comparateur d'empreintes JSON pour éviter les conversions implicites booléen/entier ; les clés dupliquées et non-finis sont refusés à la lecture par le composant M04.2.

Depuis ce dossier, Python 3.10+ :

    python3 sre_review.py --provenance SYNTHETIC_EXPECTED
    python3 sre_review.py --response sre.review.observed.json --provenance OPERATOR_TRANSCRIBED
    python3 -m unittest -v

Comparer aux [résultats synthétiques](sre.assessment.synthetic.json) et [observés](sre.assessment.observed.json). Quinze tests supplémentaires. Les empreintes lient la réponse structurée et la référence, mais ne signent ni l'origine ni l'identité ; la provenance est un marquage déclaratif. Ne jamais donner au témoin synthétique une provenance réelle. Une réponse non conforme doit être conservée comme preuve d'échec, sans normaliser ses valeurs pour obtenir un succès. L'évaluateur ne déclenche aucun connecteur.

## 4. Passage M04.5 / M05

La réponse est une recommandation pour revue, pas une autorisation, même avec neuf contrôles verts. La capture indépendante de télémétrie reste à effectuer après accord dédié ; aucun gain NRHI n'a été mesuré. M04.5 rassemblera les critères de recette, les lacunes et le contrat de passage. M05 mettra en place l'autorisation indépendante AACS ; M06 traitera l'exécution bornée et vérifiable. Aucun rôle supplémentaire n'est requis pour le présent atelier.

Coûts : l'évaluateur est hors ligne ; seule la conversation active existante est potentiellement facturable. Ne pas supprimer l'agent ni ses historiques dans ce module ; suivre la procédure de retrait distincte M03.14 après autorisation.
