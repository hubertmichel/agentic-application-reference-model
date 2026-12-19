# M03 • Journal du 19 décembre 2026

1. Référence de départ — [fusion M02.4](https://github.com/hubertmichel/agentic-application-reference-model/commit/1ce812e7eed5a483c85edae9dcdf4a663b5bc855). Lecture des sources M01 et M02 sans nouvelle collecte.
2. M03.0 — Délimitation des preuves. La révision de référence est celle du code eShop. L’état présent du laboratoire reste inconnu.
3. M03.1 — Génération du manifeste et du schéma. Les 13 identifiants déclarés sont uniques et triés. Les relations restent dans la carte M02.
4. Recette locale — Neuf tests Python réussis. Vérification complémentaire avec jsonschema Draft 2020-12 du schéma et du manifeste. Rejet de trois variantes contenant une action, un champ supplémentaire ou une santé déclarée à tort.
5. Intégration — Le workflow M03 contrôle les deux fichiers générés et exécute les tests sur les PR concernées. Consulter les résultats GitHub avant fusion.
6. Suite — Référencer les 25 relations M02 dans M03.2 et contrôler leurs extrémités. Conserver la distinction entre relations déclarées et opérations observées.

## M03.2 • 19 décembre 2026

1. Construction des 25 relations à partir du manifeste contrôlé et de la carte M02. Vérification des extrémités, des doublons et de la provenance.
2. Simulation PostgreSQL hors ligne. Cinq dépendances directes et quatre indirectes. Aucune panne provoquée.
3. Production d’une projection ARM du catalogue et d’un tableau Grafana à deux panneaux. Les deux variantes restent à valider sur les services cibles.
4. Recette reproductible dans le guide. La prochaine étape M03.3 devra distinguer état inconnu, signal périmé et panne constatée.

## Recette M03.2b et M03.2c • 19 décembre 2026

- [Grafana 12.3.2 sur runner temporaire](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50507424168/job/155844132193) — import et requêtes TestData réussis après correction de l’attente au démarrage. Deux panneaux de 13/25 et 10/9 nœuds/liens. Rendu visuel non contrôlé.
- Azure Monitor Health Models — modèle hm-aarm-m03-weu-lab01 en West Europe, sans identité managée. Déploiement ARM JSON CustomDeployment-20261219172028 terminé avec huit opérations Succeeded. Le portail a validé le modèle avant création. Aucune simulation what-if distincte n’est attestée.
- Designer — quatre liens vérifiés dans le sens racine → Catalogue eShop → webapp → catalog-api → postgres. Impact Suppressed sur Catalogue eShop, Standard sur les trois composants techniques. Racine Unknown sans signaux. Aucune panne ni propagation dynamique testée.
- Transition Bicep — conservation des noms, coordonnées et impacts. Réutilisation du modèle existant. Les prochains déploiements suivent la [procédure](views.fr.md). Ce changement de source ne redéploie pas Azure.

## 19 décembre 2026 · M03.2d · Comparatif illustré

- Après fusion de la PR #21, consultation du Designer Azure et de la règle Suppressed du catalogue en lecture seule. Deux captures cadrées sans en-tête de compte.
- Le premier rendu Grafana coupait deux nœuds. Ajustement de la hauteur par panneau et ajout du contrôle des coordonnées des libellés.
- [Recette Grafana 12.3.2](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50515361066/job/155868677914) sur instance éphémère. Vérification visuelle des deux PNG après les tests API et navigateur. Les captures sont versionnées dans le [comparatif](comparison.catalog.fr.md).
- Décision proposée pour M03.3 — mesurer le parcours Catalogue, puis comparer le résultat aux dépendances candidates. Aucune panne injectée ni opération de déploiement.

## 19 décembre 2026 · M03.2e · Extension eShop

- Conservation de la branche Catalogue et des huit ressources initiales. Ajout dans le Bicep de dix composants, de 23 dépendances et de quatre rattachements directs à la racine.
- Contrôles de couverture, cycles, identifiants, propagation et compilation dans M03 awareness. Les captures M03.2d restent celles du modèle initial.
- [Recette complète](health.fr.md) à effectuer dans Azure. Le différentiel attendu de 37 créations provient de la comparaison des modèles hors ligne. Aucune simulation Azure ni création attestée à ce stade.

## 19 décembre 2026 · M03.2e · Recette Azure après fusion de la PR #23

1. Vérification du commit da3f330 et de la [parité Bicep et ARM](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50516119541/job/155870877376). Après actualisation du Designer, 5 entités et 4 relations correspondaient au catalogue initial.
2. Comparaison des noms et des couples parent-enfant. Extraction des 37 ajouts de la référence ARM contrôlée par la CI. Retrait des dépendances de déploiement vers les ressources préexistantes, sans changer les liens fonctionnels. Paramètres limités au modèle et à la racine lab01. Validation du portail sans simulation ARM what-if distincte.
3. Déploiement incrémental CustomDeployment-20261219182203 en West Europe. Les 37 noms attendus figurent chacun une fois dans les opérations Succeeded. Aucun nouvel accès, signal ou mécanisme d’alerte.
4. Inventaire du Designer et comparaison des 25 couples techniques aux CSV du panneau général et au graphe AARM. Aucun écart. Vérification visuelle de Suppressed sur basket-api. Les PNG du [run Grafana](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50516119541/job/155870935837) sont identiques aux captures précédentes.
5. [Relevé expurgé](deployment.eshop.json) et [comparatif actualisé](comparison.fr.md). Pour une nouvelle exécution complète, attendre zéro changement fonctionnel. La santé du service reste à mesurer.

## 19 décembre 2026 · M03.3 · Santé dynamique

- La PR #24 a été fusionnée pendant la préparation. Correction du relevé M03.2c — la vue JSON de la ressource indique une identité SystemAssigned existante. Aucune identité créée par M03.3.
- Avant intervention, 13 applications Running dans la vue intégrée et racine Unknown. Navigation ponctuelle en lecture seule, 101 produits affichés et fiche Adventurer GPS Watch à 199,99 USD. Aucun achat ni résultat de latence publié.
- Après accord et [chiffrage public en EUR](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50518111119/job/155877115546), vérification des deux [modèles compilés](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50518315168/job/155877742039). Déploiements incrémentaux du portail, validation Azure sans simulation what-if distincte.
- CustomDeployment-20261219183942 — 13 opérations Reader réussies sur les seules Container Apps pour l’identité du modèle. Aucun rôle au niveau groupe, abonnement ou workspace.
- CustomDeployment-20261219184150 — 13 mises à jour d’entités réussies avec le nom technique de l’authentification existante. Un signal mémoire par composant, aucune alerte. Les 15 états et les 13 valeurs ont été vérifiés dans le graphe. Aucune dégradation forcée.
- Tableau Grafana v2 testé dans Azure Monitor via Edit as code. Les 13 valeurs rendues concordent avec les relevés Azure à la précision affichée. Les lectures successives ne constituent pas une série synchronisée.
- Après accord explicite, inscription de Microsoft.Dashboard sur Sponsorship contrôlée à l’état Registered. Sauvegarde de aarm-m03-eshop-memory-lab01 dans le groupe lab01, West Europe. Rechargement de la ressource et contrôle des 13 valeurs. Aucun partage ni instance Azure Managed Grafana. [Procédure et captures](dynamic.fr.md).

## 19 décembre 2026 · M03.4

[Essai autorisé et relevés](propagation.fr.md). CustomDeployment-20261219190223 puis CustomDeployment-20261219190319. Seuil mémoire de catalog-api à 1 % puis 80 %, critique inchangé à 90 %. Quatre états dégradés, racine saine, produit visible. Restauration relue et 15 entités saines.

## 19 décembre 2026 · M03.5

[Recette Catalogue](catalog.fr.md). Expiration initiale du sélecteur, casse corrigée, cinq contrôles visuels conformes. Codes HTTP agrégés uniquement. Pilote isolé fourni séparément. Aucun changement de configuration Azure.

## 19 décembre 2026 · M03.6

PR #27 fusionnée après trois contrôles réussis. [Protocole](business.fr.md) pour trois lots, écriture limitée à la règle dédiée, lecture conditionnelle et racine isolée. Les tests de simulation ne constituent pas une preuve de déploiement.

Déploiement CustomDeployment-20261219194750 terminé dans lab01. Table, règle Direct, identité, fédération et deux opérations RBAC réussies. Environnement restreint à main. Contrôle du format régional de l’URL d’ingestion avant lancement. Utilisation des secrets d’environnement pour masquer les valeurs dans Actions.

[Premier lancement](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50526125213) arrêté à azure/login avant la première visite. Le sujet GitHub inclut les identifiants immuables du propriétaire et du dépôt. Le correctif remplace uniquement le sujet de github-m036 et conserve l’environnement aarm-m036-lab01. Aucun élargissement de rôle.

Correction fédérée appliquée seule par CustomDeployment-20261219195401. [Pilote](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50526399686) authentifié. Premier lot à 18:55:05 UTC, cinq HTTP 200 et cinq rendus conformes rapides, maximum 1 539 ms. CustomDeployment-20261219195545 a créé l’entité et sa relation avec propagation désactivée. Le tableau dédié est décrit en Bicep.

Le premier calcul du modèle a indiqué Unknown (aucune ligne). La requête du signal ouverte dans Logs a ensuite renvoyé un score de 0. Le deuxième lot à 18:59:58 UTC confirme 5/5, avec un maximum de 1 265 ms. CustomDeployment-20261219195903 a créé la ressource Grafana mais la définition enfant a refusé l’enveloppe v2. Le contenu attendu est la propriété spec seule.

Déploiement 20261219200048 réussi pour la définition Grafana. Le modèle a retourné 0 avec impact Suppressed, 16 entités Healthy à 19:01 UTC. Le déploiement 20261219200244 a remplacé les arrondis automatiques par des suffixes explicites. Deuxième lot vérifié à 1 265 ms dans Grafana.

Le troisième lot a confirmé 5/5 à 19:04:58 UTC. Grafana affiche le même maximum de 1 237 ms. Fin du pilote après 15 visites. [Bilan illustré](pilot.fr.md).

## M03.7 · 19 décembre 2026

PR #29 fusionnée. Déploiements 20261219202228 et 20261219202303. Simulation en lecture seule sur les données, impact Standard temporaire, deux entités dégradées. Retour vérifié à Suppressed et aux 16 états initiaux. [Compte rendu](rehearsal.fr.md).

## M03.8 · 19 décembre 2026

PR #30 fusionnée. Déploiements 20261219204125 et 20261219204241. Quatre nouveaux signaux isolés, cinq panneaux concordants. Les 16 états de référence ont été conservés. Les quatre nouveaux parcours attendent leur collecte. [Protocole et résultats](journeys.fr.md).

## M03.9 · 19 décembre 2026

PR #31 fusionnée après contrôles. Déploiement 20261219205348 partiel. Azure a accepté table, règle et publication. Le rôle de lecture existait déjà. Réutiliser son identifiant et restreindre la condition aux deux tables. [Procédure de recette](transactions.fr.md).

Déploiements 20261219205651 et 20261219205947 réussis. PR #32 fusionnée. Exécution 50533061323, cinq commandes fictives confirmées Paid, sans rejeu. Les cinq agrégats ont été relus et les vues concordent. Paiement dégradé pour délai, racine saine. [Preuves](results39.fr.md).

## M03.10 · 19 décembre 2026

PR #33 fusionnée après contrôles. [Dix objectifs proposés](slo.fr.md) sur 28 jours. Paiement confirmé cinq fois sous 180 s, entre zéro et quatre fois sous 120 s. Calcul hors ligne et exercice fictif. Aucun changement Azure ni nouvelle commande. Prochaine étape prévue après validation métier des cibles, instrumenter les départs et les durées par tentative.

## M03.11 · 19 décembre 2026

[Suivi des budgets sur 28 jours](slo-operations.fr.md). Journalisation par tentative, rapprochement des résultats, burn rate du dernier jour, cinq signaux isolés et tableau dédié. Recette hors ligne. Activation et collecte continue distinctes.

La première CI M03.11 a vérifié la sonde et l’import des cinq panneaux. La capture historique attendait un seul tableau et en a trouvé deux. Exécuter l’import SLO après les captures historiques pour préserver leur environnement.

PR #34 fusionnée après correction des compteurs et des écarts connus. CI 50536910487 réussie. [Recette M03.11](slo.observed.json) en West Europe. Stockage 20261219214310 et vues 20261219214441 réussis. Cinq états inconnus concordants, racine saine, zéro commande. Maintenance ultérieure du code sans nouveau déploiement. La condition de lecture relève désormais uniquement de health.table-access.bicep, profil slo. Registre distinct obligatoire à la publication.

## M03.12 · 19 décembre 2026

PR #35 fusionnée après contrôles. [Deux paires de fenêtres](burn.fr.md) adaptées à 28 jours. Simulation en mémoire limitée au paiement et à 35 minutes. Toutes les entités restent isolées. Aucune commande et aucun groupe d’action.

Déploiement 20261219215857 réussi. Le portail confirme la condition de lecture sur les quatre tables. Déploiement 20261219215954 partiel. Azure refuse autoMitigate et resolveConfiguration ensemble. Conserver uniquement resolveConfiguration avec autoResolved et PT5M. Nouvelle soumission 20261219220118 réussie, règles fast et slow créées. Début de l’exercice KQL à 21 h 01 UTC. Grafana indique 20× et 14× pour l’aboutissement, 2× et 1,4× pour la rapidité.

Health Models confirme le paiement Unhealthy puis Healthy, avec la racine Healthy. Grafana affiche un retour à 0× sur cinq minutes malgré 14× sur une heure. La première requête a bien produit une ligne dans Logs, sans incident visible lors du contrôle. Déploiement ciblé 20261219221402 sur fast uniquement, avec une mesure simulée horodatée cinq minutes avant l’évaluation. Alerte observée à 22 h 16, heure de Paris, sur payment et completion. Le décalage testé est conservé dans la simulation. La cause du premier silence n’est pas établie.

Résolution automatique confirmée dans l’historique à 22 h 27, heure de Paris. Restauration explicite 20261219223605 réussie avec exercise à false. Les règles fast et slow sont Enabled. Les cinq parcours sont Inconnus dans les deux vues et la racine reste Healthy. [Relevé de recette M03.12](burn.observed.json).

## M03.13 · 19 décembre 2026

Après fusion de la PR #36, relecture locale de l’alerte de paiement M03.12. Six composants dans le périmètre déclaré, aucune mesure mémoire attribuable à cet essai. Exercice séparé avec deux mesures retenues sur six composants et deux mesures exclues. Six tests locaux réussis. [Dossier et procédure](incident.fr.md). Aucune opération Azure ni activation d’agent.

## M03.14 · 19 décembre 2026

PR #38. Agent pilote en France Central, application en West Europe. Authentification rétablie dans le bon annuaire. Rôle Standard User limité à l'agent. Conversation manuelle de diagnostic ; lecture de la règle et de 30 moyennes mémoire, refus Log Analytics respecté. Aucun impact client ni cause établis, aucune remédiation. [Recette et limites](sre.observed.fr.md).

## M03.15 · 19 décembre 2026

[Contrat et atelier](decision.fr.md). Onze tests locaux réussis : simulation/live, périmètre, refus d'action, cause non établie, disposition, expiration, intégrité, chronologie. La proposition du dossier paiement est CLASSIFY_EXERCISE. Le plan Azure reste une spécification ; aucune création ni activation, aucune consommation Azure additionnelle. Le registre de disposition hors ligne n'authentifie pas l'opérateur et n'autorise pas d'exécution.
