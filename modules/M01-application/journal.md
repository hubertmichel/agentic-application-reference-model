# M01 — Journal des décisions / 18 décembre 2026

1. M00 finalisé : PR #3 fusionnée. PR #2 avait installé un squelette M01.
2. Révision eShop main sélectionnée et lue au SHA f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd ; licence MIT, .NET 11, Aspire SDK 17 et AppHost inspectés.
3. Correction du chemin AZD historique : déploiement Aspire CLI natif. Aucun fork, changement métier ou agent.
4. Ajout du verrou de révision, des critères G0–G5, du diagramme, du runbook et de l’exécution CI des tests amont sur machine éphémère. Aucune souscription nécessaire pour G0–G2.
5. Michel a retenu West Europe et plafond de 20 €. Une fenêtre courte (2 h maximum proposée), revue de coûts et destruction du groupe dédié constituent la politique M01. Le seuil cloud n’est pas un mécanisme d’arrêt automatique.
6. L’environnement d’assistance ne contient ni Docker, ni .NET, ni Aspire CLI, ni Azure CLI. Les tests applicatifs doivent donc être exécutés sur GitHub Actions ou un poste configuré. Aucun compte Azure, aucune ressource cloud créée à ce stade.

## Suite
Reporter l’URL et le statut réel des runs CI ; corriger les échecs éventuels sans modifier eShop ; valider le plan cloud, l’estimation et les quotas ; déployer, tester, nettoyer ; enrichir M01 avec les preuves expurgées et les livrables pédagogiques. Pas de résultats fictifs.

## Validation locale — 18 décembre 2026
- [Run 50392916510](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50392916510), commit AARM f6774a77066ef98b92910b37604f76ddd58b0ee0 : .NET build réussi, **127 tests serveur sur 127**, 4 parcours Playwright réussis (catalogue, login, panier, commande), 0 inattendu, 0 instable, 0 ignoré ; artefact de synthèse 17268747205. Les workflows de validation documentaire ont également réussi.
- Copilot a signalé un risque de divulgation d'URL du dashboard local dans les logs Playwright. Vérification : une ligne contenait une URL avec jeton local ; runner éphémère terminé, pas de jeton Azure. Pas de valeur de jeton reproduite ici. Correction : redirection des deux flux dans un fichier éphémère privé, destruction via trap et maintien du code de sortie. Nouveau run requis avant fusion.
- Un workflow de prévisualisation hors ligne installe Aspire CLI 17.0.0, liste les étapes et exécute uniquement `aspire publish`, sans Azure login ni OIDC : compilation Bicep en ARM JSON et inventaire strictement filtré des champs de coût. Ne pas traiter cet inventaire comme un what-if ARM ni comme une estimation tarifaire. Les ressources et valeurs dynamiques doivent être résolues avant G3.

## Prévisualisation et correction — 18 décembre 2026
- [Run local corrigé 50394356544](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50394356544) réussi ; 4/4 parcours, aucun résultat inattendu, instable ou ignoré ; inspection du log Playwright : aucune URL avec jeton de dashboard. Commentaire Copilot résolu.
- [Run de preview 50394356596](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50394356596) réussi sans compte Azure : 16 Bicep compilés, inventaire expurgé conservé dans `evidence/2026-12-18-offline-inventory.json`. 13 Container Apps, min=1 ; 3 ingress externes ; ACR Basic, ACA Consumption, Log Analytics, identité managée et rôle, avec duplications des modules imbriqués. Plafond de réplicas et dimensions CPU/RAM inconnus ; aucune validation budgétaire ni déploiement.
- Ajout des diagnostics de provenance pour distinguer valeur omise, expression non résolue, valeur littérale et valeur par défaut de paramètre. Les paramètres sensibles et expressions brutes ne sont jamais exportés. Nouvelle prévisualisation nécessaire.

## Préparation OIDC et profil de laboratoire
- Le preview affiné 50395119611 confirme : CPU, mémoire et max replicas ne sont pas fournis dans les 13 Container Apps du modèle amont. L'absence ne prouve aucun plafond. Ajout d'un patch AppHost conditionnel, limité à la publication Azure ; 1 réplica min/max par application, 0,5 vCPU/1 Gio (11 applications), 1 vCPU/2 Gio (PostgreSQL et RabbitMQ) = 7,5 vCPU/15 Gio théoriques. Validation sur Bicep compilé obligatoire ; pas de garantie de bon fonctionnement ni de coût.
- OIDC : workflow manuel main avec environnement protégé, identité Reader exclusivement sur groupe vide M01, aucun appel de création/modification. Configuration Entra/GitHub à faire dans les comptes du mainteneur. Pas de déploiement Azure, ni de permissions élevées. La prévisualisation a révélé un module de création du groupe et une attribution de rôle : ne pas contourner les permissions avec un rôle de souscription global.

## Groupe Azure isolé et diagnostic CI — 18 décembre 2026
- Choix explicite de Michel : abonnement Microsoft Azure Sponsorship (identifiant non publié), utilisé également pour d'autres projets. Isolation stricte : aucune opération sur les groupes existants ni accès au niveau abonnement.
- Portail Azure : création réussie de `rg-aarm-m01-weu-lab01`, West Europe. Vue groupe vérifiée : 0 ressource, aucun déploiement. Aucun service facturable, aucune identité ni permission créée. Le budget 20 EUR est un plafond approuvé, pas une estimation ni une garantie technique.
- [Run 50396150576](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50396150576) : prévisualisation hors ligne échouée à l'étape Aspire, après application du patch ; aucune validation des tailles ni des réplicas. Les trois autres workflows (Foundation, scaffold, baseline locale) réussis. Commit a17db201fe223790b5dbe0de3680b5329bb34c9b : compilation séparée de l'AppHost et diagnostics bornés aux coordonnées et codes du compilateur, sans publication de logs Aspire bruts.
- Prochaines portes : corriger preview, vérifier les quotas et prix, configurer OIDC Reader sur le seul groupe, vérifier préflight ; prévoir un accès de déploiement séparé et strictement borné après approbation. Ne pas déployer, fusionner ou annoncer un résultat cloud en l'absence de validation.

## Validation cloud en lecture seule — 19 décembre 2026
- [PR #4 fusionnée](https://github.com/hubertmichel/agentic-application-reference-model/pull/4), commit `d8a09cb`. [Preview 50397139068](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50397139068) réussi ; artefact 17272005779 téléchargé et contrôlé : 13 apps, 13 réplicas maximum configurés par ensemble de révisions simples, 7,5 vCPU/15 Gio et trois ingress externes. Le plafond est **par révision**, pas par groupe.
- Entra : `aarm-m01-preview`, scénario OIDC à subject immuable, aucun secret client/certificat. Attribution Reader au seul groupe `rg-aarm-m01-weu-lab01`, vérifiée au portail. Environnement GitHub limité à main, revue humaine obligatoire, aucun bypass admin ; auto-revue autorisée car un seul relecteur. Les trois identifiants Azure sont stockés comme secrets de cet environnement ; valeurs non publiées.
- [Préflight 50458791976](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50458791976), `verify-access` : success. Groupe exact, vide et en West Europe vérifié. Aucun déploiement, aucun rôle d'écriture.
- Portail Azure > Quotas > Azure Container Apps > Microsoft Azure Sponsorship sélectionné > West Europe : **Managed Environment Count 1/20 (5 %)** ; 19 emplacements disponibles au moment de la consultation. Le quota de cœurs d'un environnement managé doit être contrôlé après création de cet environnement, avant démarrage des apps ; ce quota et l'éligibilité des autres ressources ne sont pas prouvés.
- Artefact public du 18/12 : compteurs actifs CPU/RAM ACA en EUR retournés à 0,0 ; impossible de les traiter comme tarifs gratuits. Prévoir interrogation USD indépendante si EUR non positif ; conversion explicite ensuite. ACR Basic : 0,1519 EUR/jour ; ingestion Analytics Logs hors franchise : 2,7255 EUR/GB ; requêtes ACA : 0,5105 EUR/million. Aucun crédit gratuit présumé.
- G3 reste ouvert : voir [revue cloud](cloud-gate.fr.md) ; mode de déploiement au scope RG, coût complet (révisions, logs, images, build et réseau), quotas résiduels, nettoyage et approbation spécifique. Aucune opération Azure d'écriture n'a été lancée.

## Candidat de déploiement isolé — 19 décembre 2026
- [PR #5 fusionnée](https://github.com/hubertmichel/agentic-application-reference-model/pull/5), commit 45df05ad ; les checks de foundation, scaffold, baseline locale et preview étaient verts. [Run tarifaire 50466463013](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50466463013) réussi ; [50466607319](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50466607319) : HTTP 429, pas de nouvelle mesure tarifaire.
- Correction du texte de README EN signalé par Copilot : préflight OIDC protégé Reader autorisé, tests/previews sans identité. Interrogation tarifaire manuelle indépendante, retry borné et tests sans réseau.
- Nouveau candidat opt-in réutilisant ACR/ACA/identité existants (RBAC séparé), Bicep bootstrap limité au scope groupe, vérifications hors ligne. Voir [conducteur détaillé](azure-lab/deployment-candidate.fr.md). Validation GitHub en attente au moment de la rédaction ; aucune écriture Azure, aucun nouveau droit, G3 non validé.

## Correction du candidat v0.3 — 19 décembre 2026
- [Run 50472307664](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50472307664) : échec hors ligne à la compilation de l'AppHost, CS1061 ligne 25 (`AddAzureUserAssignedIdentity`). Extension confirmée dans le [code Aspire v17.0.0](https://github.com/microsoft/aspire/blob/v17.0.0/src/Aspire.Hosting.Azure/AzureUserAssignedIdentityExtensions.cs) : ajout de `using Aspire.Hosting.Azure;`. Upload de l'inventaire seulement après génération réussie. Aucune opération Azure.
- Corrections revue Copilot PR #6 : groupes de concurrence séparés (PR / rafraîchissement tarifaire manuel), retry des TimeoutError borné, fixtures et tests négatifs des contrôles bootstrap. Nouvelle exécution de CI indispensable.

## M01 v0.4 — Simulation des fondations, 19 décembre 2026

- PR #6 fusionnée (1aa2382). Les cinq workflows du correctif 884f763 sont verts. Le modèle applicatif conserve un wrapper abonnement exclu de la simulation.
- Portails vérifiés. aarm-m01-deploy est Contributor sur le seul groupe dédié. aarm-m01-preview reste Reader. Fédération GitHub sans secret client, environnement aarm-m01-azure-deploy réservé à main, revue hubertmichel obligatoire sans contournement administrateur.
- Après fusion, lancer M01 Azure bootstrap What-If via Actions sur main et approuver la demande de l’environnement. Vérifier la connexion, la région et le groupe vide, puis la validation ARM et les quatre créations simulées (registre Basic, identité, workspace, environnement ACA). Le nom proposé du registre dérive de l’identifiant du dépôt. Sa disponibilité reste à vérifier.
- Enregistrer le lien de l’exécution et son résultat. En cas d’écart, arrêter et examiner les diagnostics. Le workflow ne provisionne rien. Le chiffrage complet et le quota de l’environnement restent à vérifier avant le lancement des applications.

## M01 v0.5 — Fondations du laboratoire

[Simulation 50474607433](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50474607433) réussie sur 47b6733. Connexion OIDC, groupe vide West Europe, validation ARM et quatre créations attendues vérifiées. Aucune écriture de ressource par cette simulation.

Le nouveau workflow CREATE reste manuel sur main. Avant lancement, confirmer le tarif et la disponibilité du registre, la fenêtre de deux heures, le responsable du nettoyage et l'autorisation de suppression. Sur les tarifs archivés, prévoir 0,1519 EUR pour un jour ACR Basic et 2,7255 EUR pour 1 Go de journaux, soit 2,88 EUR hors taxes pour ces deux postes. Le quota peut être dépassé. Cette estimation partielle exclut les applications et ne garantit pas le plafond de 20 EUR.

Saisir CREATE-M01 puis examiner le commit avant approbation GitHub. Le workflow répète What-If, crée les fondations en mode incrémental et compare leurs identifiants et régions au plan. Aucun rôle ajouté. Vérifier ensuite les quotas CPU, les permissions du registre et les coûts avant eShop. Si le déploiement échoue ou dépasse le délai, contrôler immédiatement les ressources partielles et les opérations ARM en cours. Aucun nettoyage automatique. Après autorisation, supprimer uniquement les ressources vérifiées du laboratoire, contrôler le groupe vide et relever ultérieurement le coût observé.

## M01 v0.6 — 19 décembre 2026, heure de Paris

- [Création vérifiée](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50487142789) de 13 h 30 à 13 h 34. Quatre ressources en West Europe. Portail ACA : environnement Succeeded, 0 sur 100 cœurs Consumption utilisés. Besoin nominal 7,5.
- AcrPull attribué à id-aarm-m01-acrpull au seul registre du laboratoire. Contributor hérité par aarm-m01-deploy. Connexion ACR puis push réel à vérifier, aucun rôle AcrPush ajouté.
- Workflow M01 Azure Deploy eShop sur main, saisie DEPLOY-M01 et approbation de l’environnement protégé. Trois entrées publiques, données fictives uniquement. Le contrôle avant Aspire refuse un démarrage après 14 h 40 Paris pour réserver 20 minutes de déploiement et 30 minutes de nettoyage. Cette fenêtre est propre à la session. Le timeout ne supprime aucune ressource et des opérations ARM peuvent continuer.
- Vérifier les 13 révisions, puis catalogue, session, panier, commande et historique. Consigner le résultat et les coûts. En cas d’échec, inventorier immédiatement les ressources partielles. Nettoyage manuel à terminer avant 15 h 30 Paris. Vérifier la portée et l’autorisation avant suppression, puis le groupe vide et les coûts différés.

## M01.3 — Recette fonctionnelle Azure, 19 décembre 2026

- [Déploiement 50488913267](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50488913267) : succès et 13 dernières révisions prêtes.
- Recette navigateur HTTPS : 101 produits, filtre Cycling avec 9 produits, fiche produit AeroLite Cycling Helmet à 129,99 USD, redirection et formulaire Identity accessibles. Session authentifiée, panier, checkout, historique et dashboard protégé restent à vérifier. Le formulaire expose les comptes de démonstration prédéfinis ; périmètre synthétique et temporaire uniquement.
- Voir [rapport M01.3](functional-acceptance.fr.md). Ajout d'une recette Playwright cloud déclenchée manuellement après fusion, avec consentement explicite et une commande fictive, sans connexion Azure. Résultat attendu : quatre parcours réussis. Aucune exécution cloud Playwright encore constatée.
- L'expiration de 15 h 30 Paris reste inchangée. Nettoyage et dépenses finales non vérifiés.

## M01.3 — Résultats cloud confirmés, 19 décembre 2026

- PR #10 fusionnée (`d8069b6`). [Recette cloud 50492008292](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50492008292) réussie à 14 h 17 Paris : 4/4 attendus, 0 inattendu, 0 instable, 0 ignoré. Login, catalogue/détail, panier ajout/modification/suppression et checkout avec nouvelle commande dans l'historique réussis ; données synthétiques uniquement. Artefact agrégé 17311960125.
- Contrôle du portail Azure : environnement Succeeded, Aspire Dashboard « Not yet active (set up) ». Pas d'activation pendant cette session ; préparer le volet observabilité et protection avec M02. G4 reste partiel pour ce volet.
- Michel souhaite conserver le laboratoire jusqu'à 15 h 30 Paris. Aucune suppression effectuée ; G5 reste en attente et les coûts constatés seront à relever après nettoyage.
