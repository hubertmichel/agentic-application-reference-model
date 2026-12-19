# M02.3 — Cartographie déclarée de Contoso Commerce
**Planete IT — 19 décembre 2026**

## Sources épinglées
- [AppHost.cs](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/eShop.AppHost/AppHost.cs) : références, URL d'identité, callbacks, attentes de démarrage, bases logiques.
- [Extensions.cs](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/eShop.AppHost/Extensions.cs) : routes YARP (catalogue, commandes, identité).
- [ServiceDefaults](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/eShop.ServiceDefaults/Extensions.cs) : instruments ASP.NET Core, HttpClient, gRPC client, métriques runtime et export OTLP si endpoint configuré ; échantillonnage AlwaysOn en Development.
- [WebApp Program](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/WebApp/Program.cs) et [Catalog API Program](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Catalog.API/Program.cs) appellent les services par défaut.
- [Déploiement M01](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50488913267) ; [recette Grafana](evidence/2026-12-19-grafana.fr.md).

## Livrables
- [Modèle JSON](dependency-map.json) : 13 composants, 25 dépendances/configurations dirigées entre composants, 5 références de callback client sur Identity, 2 callbacks propres et 10 relations d'attente au démarrage. Plusieurs bases logiques partagent le même conteneur PostgreSQL. Les relations de démarrage et callbacks sont séparées (ne pas les additionner aux 25 comme des appels réseau distincts).
- [Diagramme Mermaid](dependency-map.mmd) : les 25 liens principaux. Pointillés = URL d'identité configurée ; trait plein = référence, route ou base logique. Ce sont des relations déclarées, ni fréquences de trafic, ni flux garantis.
- Foundry et Ollama exclus du modèle du labo (options non activées). Les trois endpoints externes sont ceux déclarés dans l'AppHost, sans publier d'adresse active.

La carte rapproche les 13 noms du code des 13 applications constatées via Grafana. Elle n'établit pas à elle seule une topologie runtime. Les références au bus ne distinguent pas les producteurs des consommateurs ni les abonnements effectifs. L'attente de migration de order-processor sur ordering-api ne constitue pas un appel HTTP. Les URLs de callback enregistrées auprès d'Identity ne signifient pas que celui-ci appelle ces services.

## Atelier de corrélation local, à exécuter
Prérequis : SDK .NET compatible avec le global.json épinglé, Docker, ressources locales disponibles ; aucune identité Azure ni abonnement requis. Utiliser une nouvelle copie de travail (bootstrap refuse d'écraser une copie existante).
```bash
bash modules/M01-application/bootstrap.sh
cd .work/eshop
ESHOP_USE_HTTP_ENDPOINTS=1 UseFoundry=false dotnet run --project src/eShop.AppHost/eShop.AppHost.csproj
```
Commande de démarrage issue de la [configuration Playwright épinglée](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/playwright.config.ts) ; utiliser seulement en local. Ne pas publier la sortie contenant les URLs et jetons du dashboard. Vérifier la disponibilité de ressources dans Aspire et ouvrir son URL locale authentifiée depuis la sortie du processus. Ne pas rediriger le trafic OTLP vers une destination non approuvée.

1. Attendre la disponibilité du catalogue et de la webapp ; ouvrir la boutique locale via le dashboard.
2. Noter l'heure UTC, ouvrir le catalogue ou une fiche produit (données de démonstration), sans commande ni authentification supplémentaire.
3. Dans Traces, filtrer la fenêtre et retrouver la requête ; inspecter le span racine, les spans enfants, les noms de services, durées et statuts. Confirmer que les spans partagent le même identifiant de trace et qu'ils représentent bien l'appel attendu, pas une sonde de santé.
4. Si présent, consigner le lien webapp → catalog-api. Pour PostgreSQL, ne le déclarer que si un span DB corrélé existe ; il ne découle pas automatiquement des instruments listés dans ServiceDefaults.
5. Conserver seulement un extrait agrégé sans identifiant complet, URL, jeton, paramètres de requête, attribut client ou messages bruts ; enregistrer la fenêtre, les services, le nombre de spans et le verdict. Si aucune trace, vérifier la configuration OTLP et l'échantillonnage en local ; ne pas assimiler Playwright trace et trace OpenTelemetry.
6. Arrêter AppHost ; vérifier et nettoyer les ressources locales de démonstration spécifiquement créées. Ne pas toucher aux conteneurs tiers.

Critère de réussite : au moins un parcours fonctionnel réel et une trace corrélée avec webapp et catalog-api. Les autres liens restent déclarés ou non mesurés. Pour évaluer couverture et latence, plusieurs échantillons représentatifs seront nécessaires.

**État** : cartographie statique établie, cohérence des 13 identifiants et unicité des 25 relations contrôlées ; exécution locale non réalisée (SDK .NET et Docker absents de l'environnement de travail), traces Azure non mesurées. Aucune modification du laboratoire ni prolongation au-delà de 15 h 30 Paris.
