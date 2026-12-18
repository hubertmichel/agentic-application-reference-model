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
