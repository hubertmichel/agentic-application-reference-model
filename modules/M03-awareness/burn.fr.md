# M03.12 · Détecter un risque de dépassement du budget

**Planete IT · AARM · Contoso Commerce · West Europe · lab01**

## Une dégradation qui dure mérite une alerte

Sur une heure, 14 paiements sur 1 000 ont dépassé 180 secondes. Parmi eux, deux concernent les 100 derniers départs en cinq minutes. Pour une cible de 99,9 %, la part d’écarts permise est de 0,1 %. L’heure atteint donc **14×** la tolérance et les cinq dernières minutes **20×**. Le risque est encore actif. Si ces deux paiements étaient les seuls écarts de l’heure, le taux horaire serait de 2× et la règle rapide resterait silencieuse.

Le **burn rate** divise le taux d’écarts observé par la fraction d’erreurs permise. Une valeur de 1× correspond au rythme compatible avec l’objectif. La consommation cumulée sur 28 jours reste visible dans M03.11. Une alerte préventive peut apparaître bien avant l’épuisement du budget et se résoudre alors que le solde reste faible.

## Deux règles pour les dix objectifs

| Règle Azure Monitor | Fenêtres simultanées | Seuil inclus sur chacune | État du parcours |
|---|---|---|---|
| aarm-m03-burn-fast-lab01 | 5 min et 1 h | 13,44× | 2 · critique, sévérité 1 |
| aarm-m03-burn-slow-lab01 | 30 min et 6 h | 5,60× | 1 · dégradé, sévérité 2 |

La méthode reprend le [SRE Workbook](https://sre.google/workbook/alerting-on-slos/). Pour les 672 heures de M03.10, les seuils proposés valent 0,02 × 672 / 1 et 0,05 × 672 / 6. À trafic uniforme, cela mobiliserait respectivement 2 % du budget en une heure ou 5 % en six heures. Avec un trafic variable, suivre aussi le nombre réel de tentatives.

- Évaluer séparément l’aboutissement et la rapidité de chaque parcours. Un paiement confirmé à 150 s pénalise uniquement la rapidité. Une expiration à 180 s sans confirmation pénalise les deux. Chaque tentative compte une fois dans chaque fenêtre qui la contient.
- Pour chaque fenêtre, exiger au moins 20 départs et aucun résultat inconnu. Pour déclencher, exiger aussi au moins deux écarts dans chacune des deux fenêtres. Ces garde-fous de laboratoire restent à calibrer. Ils ne constituent pas une garantie statistique.
- Donner la priorité au niveau rapide si les deux paires du même objectif franchissent leurs seuils. Une paire complète peut déclencher si l’autre manque de données. À défaut de déclenchement, un résultat incomplet reste inconnu. Un score 0 signifie que les deux paires sont évaluables sans franchissement confirmé.
- Azure Monitor évalue les deux règles toutes les cinq minutes, par parcours et objectif. Aucun groupe d’action n’est configuré. Health Models conserve le plus mauvais score connu des deux objectifs, sans propagation. Le tableau Grafana lit les mêmes calculs KQL. Le moteur d’alerte est Azure Monitor. Il n’y a pas de seconde notification dans Grafana.

## Lire Grafana et Health Models

Le tableau aarm-m03-eshop-burn-lab01 regroupe les cinq parcours. Pour chaque objectif, X5 et X60 se lisent ensemble, puis X30 et X360. N indique les départs, U360 les résultats inconnus sur six heures. WindowEnd désigne la borne exclusive en UTC. Mode distingue LIVE et SIMULATION. Un résultat absent reste Inconnu. Ne jamais interpréter la seule disparition d’une alerte comme une guérison. Vérifier la fraîcheur, les volumes et le retour d’un score 0.

## Calcul et publication

Le calcul repart du journal privé de M03.11 et de son registre indépendant. Il retient les départs dans chaque intervalle fermé à gauche, ouvert à droite. À 12 h 08 UTC, la dernière borne exploitable est 12 h 05. Les trois minutes de décalage laissent aux paiements le temps d’aboutir. Un résultat toujours absent reste inconnu. Les totaux sur 28 jours et le lot M03.9 ne permettent pas cette reconstruction.

La règle de collecte dcr-aarm-burn-lab01 reçoit cinq lignes par publication dans AarmBurn_CL, sans identifiant de tentative ni de commande. Les lignes portent les compteurs d’écarts par objectif, la cible en points de base, les volumes et les inconnus. La requête retient la dernière publication de chaque parcours, datée de moins de dix minutes, avec une clôture vieille de trois à dix-huit minutes. Aucun historique quotidien n’est transformé en données de cinq minutes.

## Atelier hors ligne

Depuis le dossier du module ou le ZIP, utiliser Python 3.11 ou ultérieur. Les scénarios restent entièrement locaux.

```bash
python3 -m unittest test_burn -v
python3 burn_demo.py
python3 burn_views.py
```

| Scénario | Aboutissement | Rapidité | Interprétation |
|---|---|---|---|
| normal | 0 | 0 | Couverture complète |
| spike | 0 | 0 | Pic bref sans confirmation horaire |
| fast | 2 | 0 | Expirations encore actives |
| slow | 1 | 0 | Dégradation soutenue |
| recovery | 0 | 0 | Le taux horaire reste élevé, le taux court est revenu à zéro |
| gap | Inconnu | Inconnu | Une preuve manque |
| late | 0 | 2 | Confirmations à 150 s |

## Procédure d’exploitation

1. Vérifier le groupe rg-aarm-m01-weu-lab01, le workspace log-aarm-m01-weu-lab01 et la condition actuelle du rôle Log Analytics Data Reader. Comparer les tables existantes avant modification. Déployer health.burn-foundation.bicep en mode incrémental avec workspaceName. Conserver le profil burn de health.table-access.bicep lors des maintenances ultérieures pour préserver les quatre tables.
2. Compiler health.burn.bicep avec workspaceName et le paramètre authenticationSetting déjà utilisé par M03.11. Déployer avec exercise à false en fonctionnement normal. Contrôler les cinq entités aarm-*-burn en Suppressed, le tableau et les deux règles actives. Les modèles ARM fournis pour le portail sont issus de Bicep.
3. Pour une répétition autorisée sur laboratoire vide, déployer avec exercise à true et laisser Azure définir anchor à l’heure de déploiement. La requête ajoute temporairement une ligne de paiement en mémoire. La ligne est datée de cinq minutes avant l’évaluation et la clôture de huit minutes avant. Cette convention place l’exemple à l’intérieur des quinze minutes analysées par la règle. Les horodatages des publications réelles restent inchangés. Les dix premières minutes reproduisent fast. De la dixième à la trente-cinquième, recovery montre 0× sur cinq minutes et 14× sur une heure. Ensuite la ligne disparaît. Ne pas utiliser pendant une collecte réelle, car cette ligne prend la priorité sur le paiement. Vérifier la création puis la résolution dans Alertes, avec le parcours et l’objectif. Redéployer explicitement avec exercise à false même après expiration. Vérifier que la source de simulation a disparu des requêtes actives.
4. Si des registres réels autorisés existent, lancer `python3 burn.py DOSSIER --registry REGISTRE`. Contrôler les cinq lignes avant publication. Seule l’option explicite `--publish-lab01` envoie les agrégats, avec BURN_ENDPOINT, BURN_ID et la session Azure CLI autorisée. Une réponse 204 exige ensuite une vérification dans les journaux. Aucune commande ni publication planifiée ne fait partie de cette recette.
5. Pour diagnostiquer une alerte, comparer les deux fenêtres, l’objectif touché, le nombre de départs et les données manquantes. Pour le paiement, examiner la lecture de l’historique, le délai de grâce, la file et le traitement. Ne jamais rejouer un paiement pour vérifier sa santé.
6. Pour retirer M03.12 après autorisation, désactiver les règles puis retirer les seules vues dédiées, les cinq entités et les deux règles. Revenir au profil slo, retirer le rôle d’écriture de la règle burn et la règle de collecte. Conserver les journaux suivant la politique de rétention. Un déploiement incrémental ne supprime pas les ressources absentes du modèle.

[Politique SLO](slo.policy.json) · [Calcul KQL](burn.kql) · [Tests](test_burn.py) · [Modèle Azure Monitor](health.burn.bicep) · [Référence Microsoft](https://learn.microsoft.com/en-us/azure/templates/microsoft.insights/2023-12-01/scheduledqueryrules)

## Exports pour le portail

[Stockage et accès](portal/burn-foundation.json) · [Entités, tableau et alertes](portal/burn.json). Les sources Bicep font référence. Régénérer les exports depuis les modèles compilés après toute modification. La CI compare les structures en excluant les métadonnées du compilateur.

## Recette du 19 décembre 2026 · lab01

| Heure de Paris | Constat |
|---|---|
| 22 h 05 | Grafana affiche 20× sur 5 min et 14× sur 1 h pour l’aboutissement. Health Models passe le paiement à Unhealthy. |
| 22 h 11 | La fenêtre courte revient à 0×. L’heure reste à 14×. Le retour à Healthy est confirmé à 22 h 15. |
| 22 h 14 | Second essai sur la seule règle rapide. La première requête avait retourné une ligne sans incident visible. La cause reste indéterminée. |
| 22 h 16 → 22 h 27 | Azure Monitor déclenche puis résout automatiquement l’alerte de sévérité 1 pour payment / completion. |
| 22 h 36 | Lancement de la restauration avec exercise désactivé. Déploiement réussi. Les deux règles restent actives et les cinq parcours reviennent à Inconnu dans les deux vues. La racine reste Healthy. |

Les deux essais ont des horloges distinctes. Les onze minutes mesurent la durée affichée de l’alerte. La dégradation était simulée en KQL, sans écriture de mesures fictives, commande ni notification externe. La règle lente a été testée hors ligne. La publication réelle de bout en bout reste à vérifier. [Relevé des observations en UTC](burn.observed.json).
