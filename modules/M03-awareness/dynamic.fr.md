# M03.3 · Santé dynamique de Contoso Commerce

**Planete IT · eShop · West Europe · 19 décembre 2026**

Les 13 Container Apps du laboratoire transmettent un indicateur de pression mémoire à Azure Monitor Health Models. Le tableau Grafana enregistré dans Azure Monitor interroge la même métrique. Les 13 résultats concordent à la précision affichée lors de la recette.

## 1 · Lire le graphe Azure

Dans le portail, ouvrir hm-aarm-m03-weu-lab01 puis Health → Graph. Sélectionner Latest et actualiser la vue. L’actualisation de l’écran est indépendante de l’évaluation des signaux chaque minute.

![Graphe du modèle complet en état Healthy](screenshots/M033_Azure_Graph.jpg)

Les 15 entités apparaissent Healthy. Seuls les 13 composants techniques ont une mesure. La racine et le parcours Catalogue sont des entités de structure. Le parcours et les dix composants ajoutés en M03.2e restent en mode Suppressed. Les états de ces branches ne remontent donc pas à leurs parents. Consulter chaque entité avant de conclure.

## 2 · Contrôler un signal

Sélectionner webapp puis Signals. La métrique MemoryPercentage représente la part de la limite mémoire utilisée. Le signal utilise la moyenne sur une minute, avec évaluation toutes les minutes. Les seuils fixes sont des hypothèses de laboratoire à ajuster aux profils réels.

![webapp à 11 % et seuils 80 et 90 %](screenshots/M033_Azure_webapp.jpg)

| Valeur valide | État du signal |
|---|---|
| Moins de 80 % | Healthy |
| De 80 % inclus à 90 % exclus | Degraded |
| À partir de 90 % | Unhealthy |

Un résultat manquant ne vaut jamais zéro. Le contrôle local classe Unknown les valeurs invalides, absentes, futures ou âgées de plus de cinq minutes. Il est indépendant du calcul natif Azure. Les mesures de la recette ont été lues successivement sans horodatage individuel des points. Leur fraîcheur exacte ne peut donc pas être certifiée par le relevé seul.

## 3 · Comparer avec Grafana

Ouvrir Azure Monitor → Dashboards with Grafana → Saved dashboards. Sélectionner l’abonnement Sponsorship et chercher **aarm-m03-eshop-memory-lab01** dans rg-aarm-m01-weu-lab01. Le tableau enregistré utilise la source Azure Monitor, une fenêtre de cinq minutes et une actualisation par minute. Chaque panneau affiche le dernier point disponible, zéro compris.

![Tableau Grafana Azure Monitor après sauvegarde et rechargement](screenshots/M033_Grafana_lab01.jpg)

Le maximum affiché est de 14 % pour catalog-api. Redis affiche 0 % après arrondi. Ce chiffre ne permet pas de déduire une consommation nulle en octets. En cas d’écart, vérifier l’application, la minute UTC, la limite de mémoire, l’agrégation et la présence de points récents. Les anciennes cartes de trafic du tableau standard affichaient des données hors période. Elles sont exclues de ce contrôle.

## 4 · Reproduire sans écraser les signaux

1. Vérifier la cible, le coût et les droits. Le modèle et les 13 applications doivent exister dans le même groupe. Comparer les noms à [health.apps.json](health.apps.json). Pour lab01, les opérations décrites ci-dessous sont déjà réalisées.
2. Sur un nouveau laboratoire autorisé, déployer la topologie avant les signaux. Sur une installation active, ne pas réappliquer azure.eshop.bicep seul. Une écriture complète des propriétés d’entité peut effacer les signaux existants. Comparer aussi les positions, tags et réglages locaux avant toute mise à jour.
3. [health.reader.bicep](health.reader.bicep) attribue Reader à l’identité système du modèle sur chaque Container App. Vérifier les droits déjà présents et attendre leur propagation. Aucun rôle de groupe, de workspace ou d’abonnement ne fait partie du modèle.
4. Dans Authentication settings → SystemAssigned, relever le champ Name technique. [health.signals.bicep](health.signals.bicep) utilise ce nom comme paramètre. Vérifier la simulation avant chaque application. Arrêter en cas de changement hors périmètre. Ne pas appliquer sur des entités qui ont déjà d’autres signaux sans fusionner leurs propriétés.
5. Pour une nouvelle copie du tableau, utiliser [grafana.memory.v2.json](grafana.memory.v2.json) dans Edit as code du tableau vierge Azure Monitor, après substitution locale de `${SUBSCRIPTION}` par l’identifiant de la cible. La source intégrée est azure-monitor. Pour Grafana classique, utiliser [grafana.memory.json](grafana.memory.json) et renseigner les entrées à l’import. La version v2 a été vérifiée sur le portail.
6. Recharger le tableau enregistré. Contrôler les 13 noms, les seuils et les unités. Aucun identifiant d’abonnement ne doit être publié dans les fichiers du dépôt.

### Simulations Azure CLI

Depuis le module, avec l’abonnement vérifié et les variables SUB et AUTH renseignées localement, exécuter chaque simulation au moment approprié. Aucune commande ci-dessous ne déploie de ressource.

    rg=rg-aarm-m01-weu-lab01
    az deployment group what-if --subscription "${SUB:?}" -g "$rg" --mode Incremental --template-file health.reader.bicep
    az deployment group what-if --subscription "${SUB:?}" -g "$rg" --mode Incremental --template-file health.signals.bicep --parameters authenticationSetting="${AUTH:?}"

### Tests locaux

    python3 -m unittest discover
    python3 dynamic.py < samples.json

Le fichier local samples.json associe à chaque nom une valeur et un horodatage UTC. Exemple de format uniquement, sans lien avec les relevés du laboratoire.

    {"webapp":{"percent":81,"utc":"2026-01-01T10:00:00Z"}}

Le fichier [health.observed.json](health.observed.json) conserve les valeurs affichées à titre de preuve. Il ne contient pas de faux horodatages de mesure.

## 5 · Coût et limites

Le [relevé de prix public](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50518111119/job/155877115546) donne 0,2735 € par signal Health Metric Monitored et par mois en West Europe. Pour 13 signaux actifs un mois entier, compter environ **3,56 €** avant taxes, crédits, éventuels appels API et coût des applications existantes. Aucun seuil adaptatif, aucune alerte et aucune instance Azure Managed Grafana ne sont ajoutés.

Pour arrêter cette collecte après accord, retirer les signaux du laboratoire, contrôler le résultat puis retirer les seules attributions Reader ajoutées après vérification des autres usages. La suppression du tableau seule ne coupe pas la collecte. Ne pas désinscrire le fournisseur partagé à l’échelle de l’abonnement.

**La prochaine mesure doit porter sur le produit et le prix vus par le client.** La lecture ponctuelle de la montre Adventurer GPS Watch à 199,99 USD a réussi. Le taux de disponibilité, la latence et la propagation pendant une panne restent à mesurer.

[Référence Microsoft des métriques ACA](https://learn.microsoft.com/azure/azure-monitor/reference/supported-metrics/microsoft-app-containerapps-metrics) · [Autorisations Health Models](https://learn.microsoft.com/azure/azure-monitor/health-models/health-models-faq) · [Tableaux Grafana intégrés](https://learn.microsoft.com/azure/azure-monitor/visualize/visualize-use-grafana-dashboards)
