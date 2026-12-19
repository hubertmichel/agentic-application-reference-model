# M02 — Rendre Contoso Commerce observable
**Planete IT — AARM Microsoft Accelerator — v0.1**

## Objectif
Passer d'un parcours synthétique vérifié à des signaux opérationnels mesurables. M01 a établi 13 révisions prêtes et 4/4 parcours cloud, dont la commande fictive (run 50492008292). Le dashboard Aspire était désactivé. L'adoption de la télémétrie ne prouve pas une autonomie ou une maturité de production.

## Trajectoire
| Étape | Preuve attendue |
|---|---|
| M02.1 — Baseline plateforme | Requêtes webapp, CPU, mémoire, comptages de console et système sur l'environnement existant |
| M02.2 — Aspire Dashboard | Activation spécifiquement autorisée, accès authentifié, traces et métriques observées |
| M02.3 — Parcours corrélé | Rejouer catalogue ou panier synthétique, identifier un trace et ses spans, services réellement traversés |
| M02.4 — SLI et guide | Fenêtre, unité, source, définition et limites ; résultats reproductibles |
| M02.5 — Nettoyage | Inventaire, suppression autorisée, absence puis coût différé |

## M02.1 — Workflow de lecture seule
Après revue/fusion, GitHub Actions **M02 observability baseline**, branche main. Entrer OBSERVE-M02 et la date d'expiration approuvée en UTC. Pour le laboratoire historique du 19/12/2026, 15 h 30 Paris correspond à 2026-12-19T14:30:00Z. Ne pas prolonger cette fenêtre. Laisser un minimum de dix minutes ; le script s'arrête en dehors de la fenêtre. Environnement GitHub protégé aarm-m01-azure-preflight existant, identité Reader déjà configurée ; aucune extension de privilèges. Le workflow PR est uniquement hors ligne.

Le script vérifie abonnement approuvé (suffixe et correspondance exacte avec le compte), groupe, région, 13 applications, workspace et environnement, puis lien workspace. Il interroge uniquement la dernière heure, le webapp, et les deux tables de journaux du laboratoire, sans lire les messages. Les métriques sont agrégées par intervalles de cinq minutes, Requests total de la fenêtre, CPU et mémoire maxima des intervalles. Aucun double comptage dimensionnel. Un zéro observé est distinct d'une donnée absente. La collecte n'est réussie que si les trois métriques sont observées, Requests > 0, les deux comptages de logs sont lisibles et les logs console > 0. Un résultat système nul est possible et ne prouve pas une panne. Le JSON ne contient ni ID Azure, ni FQDN, ni message, ni attribut utilisateur ou trace brute.

Les requêtes Azure Monitor ne créent aucune ressource ; les limites et coûts des consultations restent à vérifier selon le plan du workspace et les compteurs tarifaires. Une absence de données ou un refus d'accès ne justifie pas une extension automatique des droits. En cas d'échec, consulter la configuration et les permissions, distinguer latence d'ingestion et absence de signal, puis revoir le périmètre.

## M02.2 — Préparer le tableau de bord
Le dashboard Aspire est un composant .NET de l'environnement ACA. Microsoft documente sa création sur un environnement existant via le portail ou `az containerapp env dotnet-component create`. Il exige des droits d'écriture (Contributor/Owner) sur l'environnement pour l'utilisateur du dashboard. L'identité Reader ne doit pas être promue. L'activation est une opération d'écriture et doit faire l'objet d'une revue de coût, de périmètre et d'une autorisation spécifique. Ne pas activer automatiquement, ne pas ajouter de compte, ne pas exposer publiquement le dashboard, ni publier l'URL ou les jetons.

L'existence du tableau de bord ne garantit pas la réception d'OTLP. Vérifier l'instrumentation existante des services et la destination des signaux depuis le code épinglé, puis observer une trace réelle après une requête synthétique. Le managed agent OpenTelemetry est une autre option, à revoir séparément : sa disponibilité seule n'instrumente pas le code et son activation peut entraîner d'autres coûts. Ne pas créer Application Insights ou nouvelle destination par défaut.

## Critères et sources
- [Résultat cloud M01](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50492008292)
- [Azure Container Apps metrics](https://learn.microsoft.com/azure/container-apps/metrics)
- [Log Analytics dans ACA](https://learn.microsoft.com/azure/container-apps/log-monitoring)
- [Aspire Dashboard ACA](https://learn.microsoft.com/azure/container-apps/aspire-dashboard)
- [Agent OpenTelemetry ACA](https://learn.microsoft.com/azure/container-apps/opentelemetry-agents)
- [Azure CLI metrics](https://learn.microsoft.com/cli/azure/monitor/metrics)
- [Azure CLI log analytics](https://learn.microsoft.com/cli/azure/monitor/log-analytics)

Statut au 19/12/2026 : **M02.1 validé** (tests hors ligne et collecte Azure réussis). [Recette et preuves](evidence/2026-12-19-recipe.fr.md) et [snapshot agrégé](evidence/2026-12-19-baseline.json). **M02.2 partiellement validé** : [Grafana intégré consulté](evidence/2026-12-19-grafana.fr.md), Aspire Dashboard non activé ([gate](dashboard-gate.fr.md)). **M02.3 cartographie déclarée préparée**, trace corrélée non mesurée : [guide et sources](dependency-map.fr.md), [JSON](dependency-map.json), [Mermaid](dependency-map.mmd). **M02.4** — [Guide des indicateurs et exercice corrigé](sli.fr.md). Contrat défini, SLI du catalogue non mesurés. M02.5 reste à valider. Aucune nouvelle activation Azure. Clôturer M01.5 avant d'engager une nouvelle session. Les preuves historiques M01.3 sont en PR #11.
