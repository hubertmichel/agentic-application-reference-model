# M02.2 — Gate Aspire Dashboard (19/12/2026)

## État constaté
- Environnement dédié West Europe `cae-aarm-m01-weu-lab01`, état Succeeded, 13 applications ; groupe `rg-aarm-m01-weu-lab01`, abonnement Sponsorship autorisé.
- Portail Azure > Overview > Aspire Dashboard : Not yet active. Le bouton set up ouvre Monitoring > Logging options. La case Aspire Dashboard est décochée, enregistrer est désactivé ; aucune modification enregistrée.
- Destination actuelle Azure Log Analytics Legacy, workspace existant du groupe dédié. Ne pas modifier cette destination.
- M02.1 [baseline validée](evidence/2026-12-19-recipe.fr.md). PR #13 fusionnée.
- Autorisation utilisateur d'activer le dashboard **conditionnée** à la vérification de compatibilité avec le budget restant (20 EUR global, fin 15 h 30 Paris).

## Décision : NO-GO temporaire
Le portail ne présente pas le coût de ce composant. [Tarification ACA](https://azure.microsoft.com/fr-fr/pricing/details/container-apps/) et [facturation ACA](https://learn.microsoft.com/azure/container-apps/billing) ne permettent pas d'identifier un prix et une allocation de calcul spécifiques au dashboard. Les estimations historiques M01 ne sont pas une facture réelle ni une garantie. Un [signalement Q&A](https://learn.microsoft.com/en-gb/answers/questions/5628787/azure-container-apps-environment-is-automatically) évoque des frais Aspire Dashboard ; ce signalement n'est pas un tarif officiel. Ne pas supposer la gratuité du composant managé. Aucune activation, aucun nouveau droit, aucune autre destination de télémétrie, aucune prolongation.

## Procédure ultérieure si coût validé et fenêtre suffisante
1. Confirmer le budget disponible, les coûts du composant et l'échéance ; laisser un délai suffisant pour la validation et la suppression autorisée.
2. Sur le seul environnement ci-dessus : Monitoring > Logging options > Aspire Dashboard. Ne modifier que cette case. Enregistrer et vérifier le statut. [Documentation Microsoft](https://learn.microsoft.com/azure/container-apps/aspire-dashboard).
3. Ouvrir le dashboard avec un compte existant autorisé (Contributor/Owner sur environnement). Ne pas promouvoir le Reader OIDC. Ne pas publier URL, jetons, données brutes.
4. Vérifier la réception des signaux OTLP et rejouer le catalogue de test ; consigner les services/spans observés, durée et erreurs. Ne pas déclarer de trace si absente.
5. Conserver preuves agrégées anonymisées, puis nettoyer uniquement après autorisation. Vérifier les coûts différés.

## Alternative sans nouvelle ressource
[Dashboards Grafana intégrés à Azure Monitor pour ACA](https://learn.microsoft.com/azure/container-apps/grafana-dashboards) : selon Microsoft, tableaux de bord prédéfinis sans configuration supplémentaire ni coût additionnel pour la fonctionnalité (preview dans la documentation). Les coûts existants de l'environnement restent applicables. Consulter CPU, mémoire, requêtes, révisions et redémarrages en lecture seule, sans créer un workspace Grafana. Cette option ne remplace pas la preuve des traces distribuées. Reporter cette preuve au prochain lab ou au test local instrumenté si nécessaire.

Statut : M02.2 préparé, activation et traces non validées. 
