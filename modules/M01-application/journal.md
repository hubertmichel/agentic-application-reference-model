# M01 — Journal des décisions / 18 décembre 2026

1. M00 finalisé : PR #3 fusionnée. PR #2 avait installé un squelette M01.
2. Révision eShop main sélectionnée et lue au SHA f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd ; licence MIT, .NET 11, Aspire SDK 17 et AppHost inspectés.
3. Correction du chemin AZD historique : déploiement Aspire CLI natif. Aucun fork, changement métier ou agent.
4. Ajout du verrou de révision, des critères G0–G5, du diagramme, du runbook et de l’exécution CI des tests amont sur machine éphémère. Aucune souscription nécessaire pour G0–G2.
5. Michel a retenu West Europe et plafond de 20 €. Une fenêtre courte (2 h maximum proposée), revue de coûts et destruction du groupe dédié constituent la politique M01. Le seuil cloud n’est pas un mécanisme d’arrêt automatique.
6. L’environnement d’assistance ne contient ni Docker, ni .NET, ni Aspire CLI, ni Azure CLI. Les tests applicatifs doivent donc être exécutés sur GitHub Actions ou un poste configuré. Aucun compte Azure, aucune ressource cloud créée à ce stade.

## Suite
Reporter l’URL et le statut réel des runs CI ; corriger les échecs éventuels sans modifier eShop ; valider le plan cloud, l’estimation et les quotas ; déployer, tester, nettoyer ; enrichir M01 avec les preuves expurgées et les livrables pédagogiques. Pas de résultats fictifs.
