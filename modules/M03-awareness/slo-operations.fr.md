# M03.11 · Piloter les budgets d’erreur métier

**Planete IT · AARM · Contoso Commerce · West Europe · lab01**

## Recette Azure du 19 décembre 2026

Les deux déploiements de lab01 ont réussi. **20261219214310** a installé la table et la règle de collecte, accordé l’écriture sur la règle et étendu la lecture à AarmSlo_CL. Le portail IAM confirme la conservation de AarmCatalog_CL et AarmJourneys_CL. **20261219214441** a installé les cinq entités, leurs cinq signaux et le tableau privé.

Dans Azure Monitor et Grafana, le catalogue, la connexion, le panier, la commande et le paiement sont tous **Inconnus**. La racine du modèle reste saine. Aucune commande, publication de démonstration ni planification supplémentaire. Cette recette valide l’installation et la concordance à vide. Elle laisse à vérifier la chaîne d’ingestion avec un registre réel complet.

[Relevé de recette](slo.observed.json) · [Exécution de compilation](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50536910487)

## Deux horizons pour décider

Le dernier lot M03.9 donne une indication immédiate sur quinze minutes. M03.11 évalue chaque jour les [dix objectifs proposés](slo.fr.md) à partir des 28 derniers jours UTC terminés. Les deux vues coexistent. Les agrégats historiques de M03.9 ne contiennent pas les durées individuelles nécessaires pour reconstituer cette fenêtre.

Pour chaque parcours, Grafana présente deux lignes. La première mesure l’aboutissement, la seconde la rapidité. Chaque ligne affiche la cible, le SLI en pourcentage, les écarts connus, le budget entier, le solde, le pourcentage consommé et le burn rate sur 24 h. Les colonnes de couverture donnent les départs du dernier jour, le volume total, les jours actifs et les résultats inconnus. La date de clôture est en UTC.

Le **burn rate sur 24 h** divise le taux d’écarts du dernier jour clos par la part d’erreurs permise. Avec une cible de 99,9 %, 2 échecs sur 500 donnent 4×. À volume variable, cette valeur ne prédit pas une date d’épuisement. Examiner le nombre de départs avant de décider. Le taux reste disponible dès une journée observée sans inconnu, même si le volume sur 28 jours est insuffisant. Ce chiffre aide au diagnostic et ne déclenche aucune alerte.

## Du navigateur au signal

1. La sonde reprend le parcours Playwright avec un seul passage. Elle enregistre chaque départ dans starts.ndjson avant l’action et écrit son résultat séparément dans outcomes.ndjson. Les clés aléatoires servent uniquement à rapprocher ces deux journaux. Le compte et les identifiants de commande restent hors des journaux.
2. Dès la première commande visible, la sonde relit cette même ligne et son montant toutes les cinq secondes au plus près de l’échéance. Elle ne soumet jamais une seconde commande. À 120 s inclus, les deux objectifs sont satisfaits. À 150 s seul le premier est satisfait. Après 180 s les deux sont manqués, même si Paid apparaît ensuite. Une annulation ou un montant incohérent arrête la sonde. Une interruption sans preuve laisse le départ inconnu.
3. Sur un stockage persistant et privé, conserver un répertoire par environnement et version avec un seul écrivain. Utiliser une copie cohérente des deux journaux pour la clôture. Les doublons et les résultats orphelins bloquent l’export. Un départ sans résultat invalide les ratios du parcours. Les écarts déjà établis restent affichés. Avant toute publication, comparer chaque départ au registre expected.ndjson sur un deuxième stockage privé, dans le même ordre. La sonde y écrit avant le journal local. L’export refuse un registre absent, vide ou divergent. Conserver les deux historiques ensemble lors des rotations. Un arrêt avant le premier enregistrement nécessite toujours un contrôle de disponibilité de la sonde.
4. À partir de 00 h 03 UTC, après vérification de la fin de collecte, recalculer la fenêtre close à minuit. Transmettre uniquement cinq synthèses à AarmSlo_CL par la règle dcr-aarm-slo-lab01. Chaque nouvelle clôture remplace la précédente dans les vues. Une ancienne synthèse expire au changement de fenêtre ou après 24 h. La requête filtre la version de politique et retient la dernière publication de la fenêtre.
5. Les cinq signaux de Health Models et les tables Grafana sélectionnent la même synthèse. Le modèle relit le score toutes les cinq minutes. La publication reste manuelle. Aucun traitement périodique ni aucune commande automatique ne sont activés.

## Décision de santé

| État | Condition | Action |
|---|---|---|
| Inconnu | Données périmées, jour absent, observation inconnue ou budget théorique inférieur à une erreur | Contrôler les départs, la sonde et l’ingestion. |
| Sain · 0 | Deux objectifs évaluables et consommation de chacun inférieure à 80 % | Examiner les tendances dès 50 %. |
| Dégradé · 1 | Au moins un budget entre 80 et 100 % inclus, sans dépassement | Revoir les changements à risque et le burn rate. |
| Critique · 2 | Au moins un budget au-delà de 100 % | Prioriser le rétablissement du parcours. |

Le résultat le plus grave l’emporte. Si un seul objectif dispose du volume nécessaire, seul un état dégradé ou critique peut remonter. Les entités restent en mode Suppressed. Pour le paiement, vérifier dans l’ordre la cadence de lecture, la période de grâce, la file, le traitement puis l’actualisation de l’historique. Une anomalie d’intégrité exige une investigation immédiate indépendamment du score.

## Atelier hors ligne

Depuis le dossier du module, avec Python 3.11 ou ultérieur, reproduire l’exercice suivant sans accès Azure ni navigateur.

```bash
python3 -m unittest test_slo test_slo_ops -v
python3 -c "from slo_demo import sample, END; from slo_ops import snapshots; print(snapshots(sample(), END)[-1])"
python3 slo_views.py
```

Le jeu fictif contient 10 000 paiements, 8 expirations et 72 autres confirmations tardives. Les deux budgets ont consommé 80 %. Le solde est de 2 et 20 écarts. Le score vaut 1. Les écarts sont anciens et le dernier jour est sans erreur, donc le burn rate vaut 0×. Ce contraste explique pourquoi il faut lire les deux horizons ensemble.

## Mise en service sous contrôle

- Compiler health.slo-store.bicep, health.table-access.bicep et health.slo.bicep. Vérifier les changements en mode incrémental dans rg-aarm-m01-weu-lab01. Pour le stockage, fournir workspaceName. Confirmer l’identité id-aarm-catalog-lab01 et la condition existante sur les tables déjà autorisées. Interrompre si d’autres accès seraient écrasés. La nouvelle condition conserve les deux tables historiques et inclut AarmSlo_CL. Le droit d’écriture porte uniquement sur la nouvelle règle.
- Déployer le stockage, puis health.table-access.bicep avec workspaceName et le profil explicite slo. Pour les vues, fournir workspaceName et le paramètre authenticationSetting déjà utilisé en M03.9. Vérifier cinq nouvelles entités aarm-*-slo en Suppressed et le tableau privé aarm-m03-eshop-slo-lab01. Vérifier l’absence de score sans données. Ne jamais injecter le jeu de démonstration dans lab01.
- Après accord explicite pour une commande fictive, utiliser un poste Linux sécurisé avec Chrome, Azure CLI connecté au bon abonnement avec lecture de webapp, Playwright et les paramètres ESHOP_URL et DEMO_PASSWORD du laboratoire. La commande manuelle `python3 slo_probe.py DOSSIER --registry REGISTRE --consent LAB01-ONE` peut créer une commande. En cas d’interruption, vérifier l’historique avant toute nouvelle action. Utiliser deux répertoires privés distincts en mode 0700. La sonde vérifie le nom DNS de webapp auprès d’Azure. Aucun rejeu automatique.
- Contrôler hors ligne avec `python3 slo_publish.py DOSSIER --registry REGISTRE`. Vérifier les cinq lignes, la date de clôture, la couverture et l’absence de données personnelles. Pour publier après accord, utiliser la session Azure CLI de l’identité habilitée, les sorties ingestionEndpoint et ruleId dans SLO_ENDPOINT et SLO_ID, puis ajouter `--publish-lab01`. Contrôler la présence des cinq lignes dans les journaux, les dix valeurs Grafana et les cinq scores Azure après actualisation. Une réponse HTTP 204 confirme uniquement la prise en charge.
- En cas d’écart, arrêter les envois. Retirer les cinq entités SLO et le tableau dédié après validation. Restaurer la condition de lecture M03.9 sur les deux tables avec le profil journeys, retirer le rôle de publication dédié et la règle. Conserver la table selon la rétention convenue avant toute suppression autorisée. Préserver les autres ressources.

## Limites de la recette

Le déploiement initial regroupait le stockage et la lecture. La version de maintenance sépare ces modèles pour que les déploiements de stockage préservent les droits. Le profil slo reprend la condition vérifiée dans Azure.

La CI utilise un site intercepté par Playwright, une instance Grafana temporaire et une compilation Bicep sans connexion Azure. Elle ne valide ni le service KQL distant, ni les permissions effectives, ni le rendu du portail Azure. Les objectifs demeurent des propositions. La conservation durable des journaux et la cadence de collecte doivent être décidées avant un usage continu.
