# M03.2e — Modèle de santé eShop complet

> **Après M03.3** — [Procédure des signaux](dynamic.fr.md). Ne pas rejouer le modèle de topologie seul sur les entités instrumentées. Il pourrait retirer leurs signaux.

**Recette du 19 décembre 2026** — [37 ajouts réussis](deployment.eshop.json). Le [comparatif actualisé](comparison.fr.md) présente le modèle complet. Pour un nouveau déploiement sur ce même état, attendre zéro modification fonctionnelle.

Le nouveau [point d’entrée Bicep](azure.eshop.bicep) et ses [paramètres lab01](azure.eshop.lab01.bicepparam) reprennent les huit ressources de M03.2c. Utiliser uniquement ce point d’entrée pour les prochains déploiements complets. Le modèle Catalogue reste un témoin historique pour les tests. Les [captures M03.2d](comparison.catalog.fr.md) précèdent cette extension.

## Périmètre vérifiable

| Couche | Entités |
|---|---|
| Web et mobile | webapp, mobile-bff |
| API | catalog-api, basket-api, identity-api, ordering-api, webhooks-api |
| Traitements et client de webhooks | order-processor, payment-processor, webhooksclient |
| Infrastructure | postgres, redis, eventbus |

Les 13 composants reprennent les 25 dépendances du [graphe de référence](application.graph.json). Une seule entité postgres dessert cinq consommateurs. Les relations représentent les déclarations de l’AppHost, y compris les URL de configuration. Vérifier leur usage effectif avant d’activer la propagation.

La racine existante rejoint webapp via Catalogue eShop. Elle rejoint directement mobile-bff, webhooksclient, order-processor et payment-processor. Ces six liens de structure portent le total à **31 relations** pour **15 entités visibles** avec la racine et le parcours. Le Bicep gère 14 entités et 31 relations. Il ne crée ni modèle parent, ni racine, ni identité, ni signal, ni alerte.

Les dix nouveaux composants sont en mode Suppressed. L’état d’un composant partagé est ainsi isolé de tous ses parents. Le parcours Catalogue conserve Suppressed et ses trois composants conservent Standard. Avant M03.3, examiner notamment les dépendances partagées et les références d’identité. Aucune disponibilité ne se déduit de cette topologie.

## Vérification et déploiement

Depuis le dossier du module, lancer les contrôles hors connexion Azure avec Bicep installé. La CI effectue les mêmes comparaisons. Toute modification du graphe impose une revue du Bicep.

    set -euo pipefail
    out="$(mktemp -d)"
    python3 -m unittest discover
    python3 graph.py
    for template in catalog eshop; do
      az bicep build --file "azure.$template.bicep" --outfile "$out/$template.json"
      az bicep build-params --file "azure.$template.lab01.bicepparam" --outfile "$out/$template.params.json"
    done
    python3 check_bicep.py "$out/catalog.json" "$out/catalog.params.json" "$out/eshop.json" "$out/eshop.params.json"

Dans la session Azure autorisée, confirmer l’identifiant complet de l’abonnement Sponsorship, la région et le nom technique de la racine. Vérifier les quotas et le coût avant application. Le suffixe seul ne suffit pas.

    sub="$(az account show --query id -o tsv)"
    [[ "$sub" == *ebf0 ]] || exit 1
    rg=rg-aarm-m01-weu-lab01
    model=hm-aarm-m03-weu-lab01
    [[ "$(az resource show --subscription "$sub" -g "$rg" --resource-type Microsoft.CloudHealth/healthmodels -n "$model" --query location -o tsv)" == westeurope ]] || exit 1
    az deployment group what-if --subscription "$sub" -g "$rg" --mode Incremental --parameters azure.eshop.lab01.bicepparam

À partir du catalogue initial, attendre 10 nouvelles entités et 27 nouvelles relations, sans suppression ni modification fonctionnelle. Examiner tout écart, toute collision de noms et tout résultat non évalué. Arrêter si les dépendances partagées sont refusées. Après revue et accord de déploiement, exécuter dans la même session.

    az deployment group create --subscription "$sub" -g "$rg" --name aarm-m03-eshop --mode Incremental --parameters azure.eshop.lab01.bicepparam

Dans Designer, contrôler les 15 entités et les 31 relations, les cinq consommateurs de postgres, le lien basket-api vers redis et la connexion de payment-processor à eventbus. Vérifier les impacts, capturer le graphe sans en-tête de compte et consigner le résultat dans le journal. Relancer la simulation pour vérifier la stabilité.

En cas de retour arrière autorisé, retirer seulement les 27 relations puis les 10 entités effectivement ajoutées, après vérification des dépendances ultérieures. Un redéploiement incrémental du catalogue ne les efface pas.
