# M01 — Déployer l’application

Réutiliser .NET eShop sans réécrire le métier. Démarrer localement puis utiliser le chemin de déploiement Azure fourni par la révision amont, s’il est compatible.

Prérequis : Git, Docker, SDK .NET exigé par global.json, Azure CLI et azd. Utiliser un environnement Azure isolé hors production.

Depuis la racine du dépôt, exécuter `bash modules/M01-application/bootstrap.sh <SHA-validé>`. Suivre le README amont pour démarrer AppHost. Noter la révision, le SDK et les résultats des tests du site marchand. Ne pas exposer le tableau de bord Aspire sur Internet.

Avant Azure, inspecter azure.yaml et l’infrastructure amont. En leur absence ou en cas d’incompatibilité, arrêter et préparer une adaptation revue. Si compatible, exécuter depuis le checkout `azd auth login`, `azd env new aarm-m01`, puis `azd provision --preview` si disponible. Vérifier région, quotas, ressources et coûts avant `azd up`. Tester le site et les services. Nettoyer avec `azd down` dans cet environnement dédié et vérifier les ressources facturables résiduelles.

Critères : révision figée, test local réussi, plan cloud revu, test cloud et nettoyage réussis avant de déclarer le module opérationnel. Aucun agent ni droit d’écriture agentique. Statut : squelette non déployé.
