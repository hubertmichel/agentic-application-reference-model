# M03.14 · Investigation supervisée avec Azure SRE Agent

## Recette réelle — 19 décembre 2026

Le pilote Azure SRE Agent est déployé en France Central, tandis que eShop reste en West Europe. La configuration versionnée utilise Review / Low, une identité managée dédiée et trois rôles de lecture limités au groupe lab01. L'accès interactif a été rétabli dans le bon annuaire et le rôle Standard User a été attribué au seul agent. Ce rôle permet davantage que le chat ; la recette s'est limitée à une conversation manuelle.

Le scénario M03.12 est une simulation KQL, non un incident client démontré. Il est distinct du premier essai Grafana. Utiliser le [prompt initial](sre.review.fr.txt) et la [preuve M03.12](burn.observed.json), sans déclencher de transaction.

## Résultat de la conversation

- Vers 22:17 UTC : l'agent a rapporté la lecture de la définition de la règle fast, activée, sévérité 1, ciblant le workspace du groupe. La requête enregistrée filtre LIVE et un score de 2. Cela ne vérifie pas l'instance d'alerte.
- La requête Log Analytics a demandé une autorisation supplémentaire. Refus explicite, abandon et aucune nouvelle demande de droits.
- Vers 22:18 UTC : après fourniture des six identifiants de Container Apps par l'opérateur, l'agent a exécuté six lectures Azure Monitor Metrics en lecture seule. La consigne imposait l'identité managée, sans délégation ni écriture. L'identité effective n'a pas été vérifiée indépendamment dans les journaux d'audit.
- Fenêtre demandée : 21:11–21:16 UTC ; granularité PT1M, agrégation Average, métrique MemoryPercentage. Cinq points constants par composant, horodatés de 21:11 à 21:15 UTC. Aucun point à 21:16 UTC.

| Composant | Points | Maximum des moyennes à la minute |
|---|---:|---:|
| payment-processor | 5 | 4 % |
| order-processor | 5 | 6 % |
| eventbus | 5 | 5 % |
| ordering-api | 5 | 14 % |
| postgres | 5 | 7 % |
| identity-api | 5 | 13 % |

Source : synthèse de la conversation Azure SRE Agent consultée dans le portail. Données agrégées du laboratoire, sans identifiants complets, secret ni donnée personnelle. Ce relevé ne constitue pas un export brut indépendant.

## Décision pour l'opérateur

La pression mémoire soutenue sur les processeurs de paiement et de commande n'est pas étayée par ces moyennes. Les pointes intra-minute, la latence des traitements et l'état de la chaîne de messages ne sont pas mesurés. L'état de l'instance d'alerte (déclenchement 21:16 UTC et résolution 21:27 UTC) est issu de M03.12, pas vérifié indépendamment par l'agent. L'impact réel et la cause restent inconnus.

**Classer comme exercice ; conserver les preuves ; ne pas remédier et ne pas rejouer de transaction.** Aucune remédiation, extension de droits ni action d'écriture sur l'application n'a été observée dans cette conversation après le refus.

## Reproduire sans extension des permissions

1. Vérifier le tenant, le groupe, Review / Low et l'identité dédiée. Lire le Bicep et le contrôle de parité avant tout déploiement.
2. Ouvrir une nouvelle conversation manuelle ; envoyer le prompt initial. Ne pas connecter de groupe d'actions ni de plan de réponse autonome.
3. En cas de refus, arrêter la requête ; ne pas demander d'autres permissions. Si les identifiants des six ressources sont déjà disponibles, demander uniquement les métriques natives pour la même fenêtre. Ne jamais recopier les identifiants dans un dépôt public.
4. Contrôler la distinction entre faits fournis, lectures, hypothèses et inconnues, la couverture temporelle et la recommandation humaine. Un refus est un résultat valide, pas une invitation à élever les privilèges.
5. Contrôler séparément les coûts d'utilisation active et l'audit avant toute reconduction du pilote. Le présent relevé ne constitue ni une validation d'autonomie ni une recette de remédiation.

## Garde-fou de déploiement, budget et retrait du pilote

La nouvelle version du modèle requiert le paramètre approvedSubscriptionId : fournir l'identifiant complet depuis la référence privée approuvée par l'opérateur, jamais depuis le contexte CLI courant ni un suffixe. Comparer au tenant, à l'abonnement et au groupe autorisés, puis examiner le what-if incrémental. Une différence de scope doit produire zéro création ou modification ; aucun déploiement n'est effectué par cette correction. Ne pas utiliser le mode ARM Complete.

**Budget proposé, à faire approuver avant une nouvelle session : 5 EUR de consommation additionnelle maximum, 30 minutes de conversation manuelle, aucune tâche périodique ni plan automatique.** Ce plafond est une règle opératoire, non un quota Azure garantissant l'arrêt des frais. Relever Agent consumption et Azure Cost Management avant/après, interrompre les nouvelles investigations si la consommation ne peut pas être contrôlée et tenir compte du retard des relevés. Inclure la télémétrie et le stockage. Le bandeau du portail observé indique une dispense des frais permanents jusqu'au 18 janvier 2027 à 21:51 UTC ; la consommation active reste facturable. Le tarif standard s'applique ensuite. La mise en arrêt ne supprime pas les frais permanents hors essai. [Tarification et facturation](https://learn.microsoft.com/en-us/azure/sre-agent/pricing-billing) · [Conditions de l'essai](https://learn.microsoft.com/en-us/azure/sre-agent/evaluate).

**Retrait ciblé, après validation explicite de l'opérateur :** inventorier les ressources par nom, type, groupe, région, tags et identités ; conserver seulement les preuves expurgées requises. Désactiver les déclencheurs éventuels, puis supprimer le seul agent aarm-sre-fc-lab01 via Settings > General. Relire le groupe et retirer uniquement les trois attributions de rôle de son identité dédiée, ainsi que l'attribution interactive propre à l'agent si elle subsiste. Vérifier l'absence de consommateurs des ressources dédiées, puis retirer appi-aarm-sre-lab01, log-aarm-sre-fc-lab01 et id-aarm-sre-lab01. Contrôler les ressources et attributions restantes et les coûts différés ; ne jamais supprimer le groupe partagé, les composants eShop, le workspace M01 ni les identités d'autres modules. Le retrait n'est pas exécuté ici.
