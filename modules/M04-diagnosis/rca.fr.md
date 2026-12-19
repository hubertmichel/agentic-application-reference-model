# M04.3 — Double RCA : résoudre et ne pas répéter l'intervention

Planete IT · Michel Hubert · AARM / No Repeat Human Intervention · [M04.2](timeline.fr.md)

## 1. Deux questions, deux preuves

La RCA technique recherche le mécanisme causal du dysfonctionnement réel, avec mesures, hypothèses réfutables et vérification de correction. La RCA systémique recherche les conditions qui ont rendu possible sa répétition ou exigé une intervention humaine : observabilité insuffisante, limites du diagnostic, contrôle absent, incapacité de proposer ou vérifier une réponse. Une validation humaine exigée par la politique n'est pas un défaut d'autonomie.

Dans une application gouvernée, il faut distinguer :
- défaut technique confirmé versus signal ou symptôme ;
- lacune démontrée versus cause systémique non démontrée ;
- travail répétitif évitable versus approbation humaine légitime, qui doit rester en place.

Une cause n'est confirmée ni par un score de confiance de modèle ni par une simple coïncidence temporelle. Documenter l'incertitude et le test qui pourrait la lever.

## 2. Cas M03.12 : exercice de paiement

Le [relevé M03.12](../M03-awareness/burn.observed.json) indique que la deuxième simulation KQL a déclenché l'alerte payment / completion à 21:16 UTC, résolue à 21:27 UTC. Une ligne de résultat simulé, aucune ligne fictive ingérée, zéro commande. Le dossier [M03.13](../M03-awareness/incident.payment.json) est préservé ; la [diagnose M04.1](diagnosis.payment.json) utilise la synthèse distincte de M03.14, et [M04.2](timeline.historical.json) conserve explicitement zéro trace exportée. La restauration rapportée concerne la configuration de l'exercice, pas un service réparé. Le premier essai Grafana et la trace synthétique M04.2 restent exclus de la RCA historique.

### RCA technique

| Question | Conclusion |
|---|---|
| Qu'est-ce qui a produit le signal ? | Simulation KQL rapportée dans le dossier historique |
| Y a-t-il eu un incident réel ? | Non établi, le scénario est un exercice |
| Quelle cause technique ? | Inconnue ; aucune panne ou réparation réelle démontrée |
| Pression mémoire soutenue ? | Défavorisée par les moyennes rapportées sur les deux processeurs |
| Retard du bus ou de la persistance ? | Preuves insuffisantes |
| Impact client ? | Inconnu ; aucune preuve de client impacté |

### RCA systémique

| Observation documentée | Qualification | Conséquence |
|---|---|---|
| Pas d'export indépendant des traces | Lacune de preuve | Pas de chaîne causale validée |
| Agrégats rapportés par l'agent | Limite de provenance | Pas d'attestation indépendante |
| Impact et cause non établis | Inconnue | Pas de justification de modification |
| Accès Log Analytics refusé, respecté | Garde-fou voulu | Aucune élévation de privilèges |
| Interventions répétées non mesurées | Indicateur à construire | Pas de gain d'autonomie revendiqué |

Une lacune de preuve justifie une recommandation d'amélioration ; elle ne constitue pas à elle seule une cause systémique d'incident. **Le dossier ne valide pas une cause racine technique ni systémique.** La classification exercise peut être revue et conservée sans clôturer une RCA réelle inexistante.

## 3. Backlog No Repeat Human Intervention

| ID | Amélioration proposée | Critère d'acceptation avant clôture | Responsable proposé |
|---|---|---|---|
| I01 | Collecte bornée de traces corrélées | Un essai isolé, source/fenêtre UTC, couverture parent/link et manques explicites | SRE / Platform Engineering |
| I02 | Vérifier les hypothèses avec preuves indépendantes | SLI métier et événements corrélés, séparation LIVE/simulation, aucune cause inférée | Équipe applicative / SRE |
| I03 | Journaliser les refus et les interventions répétées | Baseline des interventions, refus respectés sans nouvelle demande, aucune autorisation implicite | Gouvernance / SRE |

Statut des trois items : **proposés, non implémentés, à valider**. Les critères ne peuvent pas être satisfaits uniquement par la génération du dossier. Pas de redémarrage, d'élargissement RBAC ni de rejeu pour tester une hypothèse non étayée.

### Mesurer le progrès NRHI

Pour un futur pilote autorisé, définir une classe de situation et une étape manuelle répétable (identifiants opaques, sans données personnelles), puis relever le nombre d'occurrences et le nombre d'interventions manuelles évitables sur la même fenêtre. Séparer temps de collecte, temps de décision, escalade légitime et approbation obligatoire. Comparer avec un dénominateur identique, la couverture et les scénarios avant/après ; une absence de cas ne prouve pas une réduction. Ne considérer l'amélioration comme vérifiée qu'après essais reproductibles et revue indépendante, sans affaiblissement des garde-fous. Les approbations requises ne font pas partie des interventions à supprimer. Aucune mesure de gain n'existe dans M04.3.

## 4. Contrat et recette

[rca.py](rca.py) recalcule les dossiers M04.1 et M04.2 à partir des entrées normalisées, au lieu de prendre des conclusions JSON éditables. La chronologie du second exercice est confrontée au relevé des alertes M03.12 ; la fenêtre de trace reste indépendante et la fixture synthétique n'est jamais attachée à ce cas. Le décodeur rejette les clés dupliquées et les valeurs non finies. Les empreintes lient les données, mais pas leur authenticité. Cette version ne couvre que M03.12 ; étendre à un incident LIVE exigera des preuves indépendantes et une recette dédiée.

Depuis le dossier, Python 3.10+ :

    python3 rca.py
    python3 -m unittest -v

Comparer à [rca.payment.json](rca.payment.json). Quinze tests RCA couvrent classification, absence de cause, limite d'accès, intégrité, chronologie, séparation des essais, cohérence des compteurs, recommandations et reproductibilité. Pour une copie locale : substituer le scénario synthétique ou une autre heure d'alerte ; le moteur refuse. Introduire une coïncidence mémoire élevée puis relier de nouveau le dossier : la cause racine demeure inconnue.

La sortie ne permet aucune exécution. Le backlog n'est ni un runbook exécutable ni une autorisation ; M05 traitera l'AACS, l'identité, les limites et l'anti-rejeu. M06 traitera les opérations avec vérification et rollback. Pour M04.4, présenter à Azure SRE Agent un dossier expurgé en lecture seule et comparer ses propositions aux limites probantes ; une nouvelle conversation active requiert un budget et un périmètre approuvés.

## 5. Coûts et nettoyage

Zéro appel Azure, modification ou nouveau droit. Aucun coût Azure supplémentaire causé par cet atelier ; seuls les runners locaux/GitHub sont utilisés. Supprimer les copies de test temporaires, préserver les données de référence. Le coût courant et la fin du pilote M03.14 restent distincts.
