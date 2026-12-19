# M03.6 · Le bon produit au bon prix

**Planete IT · Contoso Commerce · West Europe · lab01**

Chaque lancement manuel sur main exécute trois lots de cinq navigations anonymes espacés de cinq minutes entre débuts de lot. Chaque visite dispose de son propre contexte Chrome. Aucun achat ni préchauffage. Chaque lot complet transmet une ligne agrégée à AarmCatalog_CL. Les indicateurs décrivent ce lot, sans prétendre mesurer un SLO horaire.

## Préparation

1. Vérifier le groupe rg-aarm-m01-weu-lab01, la région, le workspace associé et les 15 entités de référence. Compiler health.ingestion.bicep et health.business.bicep. Déployer séparément en mode incrémental. Ne jamais rejouer la topologie de base pour cet essai.
2. Réserver l’environnement GitHub aarm-m036-lab01 à main avant la fédération. Le modèle ingestion reçoit workspaceName. Il ajoute la table, la règle Direct et une identité managée dédiée. Monitoring Metrics Publisher est limité à la règle. Vérifier la condition de Log Analytics Data Reader sur la seule table AarmCatalog_CL. Arrêter si elle manque.
3. Définir les secrets d’environnement AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID, DCR_ENDPOINT, DCR_ID (identifiant immuable) et ESHOP_URL. Renseigner les valeurs depuis les sorties du déploiement et la page webapp, sans mot de passe ni clé. GitHub masque ainsi ces identifiants dans les journaux. Après fusion, lancer M03.6 catalogue lab01 une fois. Aucun déclencheur périodique.
4. Vérifier la première ligne depuis Logs. Déployer health.business.bicep avec workspaceName et le nom technique authenticationSetting de M03.3. Garder propagateToRoot à false. La nouvelle entité se rattache à la racine en impact Suppressed, séparément des dépendances mémoire.
5. Déployer health.dashboard.bicep avec workspaceName dans le même groupe. Ce modèle remplace les deux marqueurs du tableau v2 par les identifiants de la cible. La définition default concerne uniquement aarm-m03-eshop-business-lab01. Aucun partage. Le format classique sert aux instances Grafana disposant de la source Azure Monitor.
6. Comparer les trois lignes et les six valeurs du tableau avec le dernier lot. Lire le graphe et vérifier le maintien des 13 signaux mémoire. Après 15 minutes sans lot, contrôler l’absence de valeur dans les deux outils. Ne pas traiter la dernière couleur comme preuve de fraîcheur.

## Interprétation et démonstration isolée

| Score | Règle sur cinq départs | État attendu |
|---|---|---|
| 0 | Cinq succès en 2 s au plus | Healthy |
| 1 | Un succès au moins, avec échec ou lenteur | Degraded |
| 2 | Aucun succès avant 10 s | Unhealthy |
| Vide | Lot absent, incohérent ou périmé | Inconnu, à vérifier |

Un HTTP 200 ne suffit pas. Le lien doit contenir le nom et le prix attendus et viser la fiche 99. La durée maximale inclut les échecs. Un lot incomplet arrête la publication. Le lot précédent peut encore être visible pendant 15 minutes. Un incident de sonde ou de données de référence exige un diagnostic avant toute intervention.

Depuis le module, exécuter `python3 -m unittest test_business` pour rejouer localement cinq succès, un prix erroné, cinq erreurs métier puis le retour au vert. Ces données ne sont jamais injectées dans Azure.

## Arrêt

Le pilote se termine après trois lots. Le signal Azure continue à interroger la table toutes les cinq minutes. Pour désactiver le dispositif après accord, retirer la fédération, les deux attributions dédiées, le lien puis la nouvelle entité, la règle et l’identité. Conserver les preuves avant toute suppression de la table ou du tableau. Préserver le workspace et les ressources des modules précédents.

[Schéma Azure](https://learn.microsoft.com/azure/templates/microsoft.cloudhealth/healthmodels/entities) · [Collecte](https://learn.microsoft.com/azure/azure-monitor/logs/logs-ingestion-api-overview) · [Accès conditionnel](https://learn.microsoft.com/azure/azure-monitor/logs/granular-rbac-use-case)


## Maintenance depuis M03.11

La lecture des tables est gérée uniquement par health.table-access.bicep après création du stockage. Pour un laboratoire arrêté à ce module, choisir le profil catalog. Sur lab01 déjà en M03.11, conserver le profil slo. Un redéploiement du stockage seul préserve les accès.
