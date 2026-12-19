# M03.9 · De la fiche produit au paiement fictif

**Planete IT · Contoso Commerce · West Europe · lab01**

## Ce que Playwright vérifie

Le pilote ouvre cinq contextes Chrome indépendants sur le même compte de démonstration M01. Chaque contexte vérifie successivement le catalogue, la connexion, le panier et la commande. Après la cinquième commande, le navigateur consulte l’historique toutes les cinq secondes pendant trois minutes au maximum. Seule la ligne du bon montant portant le nouvel identifiant de commande et le statut Paid valide le paiement fictif.

| Parcours | Preuve recherchée | Seuil M03.8 |
|---|---|---:|
| Catalogue | HTTP 200, montre Adventurer GPS Watch, 199,99 USD et lien vers la fiche 99 | 2 s |
| Connexion | Redirection vers l’identité du laboratoire, retour et nom du compte de démonstration | 3 s |
| Panier | Panier initial vide, quantité 1 puis 2, total 399,98 USD puis retrait vérifié | 3 s |
| Commande | Une seule nouvelle ligne dans l’historique, à 199,99 USD | 5 s |
| Paiement fictif | État Paid de cette même ligne, sans transaction bancaire | 10 s |

Le temps de paiement va de la confirmation de la commande à la première lecture de Paid. Il inclut l’attente des autres passages et la fréquence de lecture. C’est une borne supérieure du délai visible. La configuration amont prévoit une minute de grâce puis un contrôle toutes les 30 secondes. Une dégradation sur ce critère appelle donc une revue du seuil avec le métier avant toute action sur le service.

## Du navigateur aux deux vues

Chaque ligne de AarmJourneys_CL contient uniquement le nom du parcours, la date du lot, les nombres de départs, de réussites et de réussites dans le délai, ainsi que la durée maximale. Les identifiants de commande restent en mémoire pendant le test. Les cinq lignes sont envoyées ensemble à la règle dcr-aarm-journeys-lab01. Aucun corps de réponse, cookie ou formulaire ne figure dans les preuves.

Pour conserver la compatibilité M03.6, le catalogue prend le dernier lot entre les deux tables, avec contrôle du compteur HTTP sur la source historique. Les quatre autres parcours lisent uniquement la table dédiée.

Le modèle et le tableau privé aarm-m03-eshop-journeys-lab01 utilisent la même sélection KQL par parcours sur quinze minutes. Un score 0 correspond à cinq contrôles conformes dans le délai. Une réussite au moins avec un défaut donne 1. Cinq échecs explicites donnent 2. Sans preuve suffisante, le parcours reste inconnu. Le pilote s’arrête sur anomalie avant publication si un contrôle de sécurité ou un prérequis échoue. Il ne convertit pas un arrêt en échec métier. Un lot précédent peut rester visible pendant quinze minutes.

## Procédure de déploiement

1. Vérifier la référence M03.8, les vingt entités et la disponibilité du compte de démonstration. Ne pas utiliser ce compte en parallèle. Le workflow manuel partage la file de M03.6 et n’autorise pas une seconde tentative GitHub du même lancement.
2. Exécuter `python3 transactions_views.py` et `python3 -m unittest test_transactions`. Compiler health.transactions-store.bicep puis health.transactions.bicep. Comparer les cibles au groupe dédié.
3. Déployer le stockage en mode incrémental. L’identité GitHub existante reçoit le rôle de publication sur la nouvelle règle uniquement pour ce flux. Azure refuse deux attributions du même rôle au même principal sur le même périmètre. Conserver l’identifiant M03.6 du lecteur et limiter sa condition aux deux tables AARM. Rejouer le seul ancien modèle d’ingestion retirerait la lecture de la nouvelle table.
4. Reporter les sorties ingestionEndpoint et ruleId dans les secrets d’environnement JOURNEYS_ENDPOINT et JOURNEYS_ID de aarm-m036-lab01. Conserver les valeurs M03.6. Aucun secret client Azure.
5. Appliquer le modèle de vues avec le workspace et le paramètre d’authentification existants. Vérifier les cinq entités, l’impact Suppressed et la définition du tableau de parcours. Le tableau historique M03.6 continue de lire son ancienne table.
6. Sur main, dans GitHub Actions, déclencher une seule fois M03.9 transactions lab01 avec LAB01-5 pour un lot autorisé. En cas d’arrêt, lire le compteur de soumissions avant toute décision. Ne jamais rejouer un envoi ambigu. Une commande apparaît dans l’historique même si sa confirmation de paiement est encore en attente.
7. Comparer les compteurs GitHub aux états Azure Monitor et Grafana dans la fenêtre de fraîcheur. L’acceptation HTTP de la collecte ne suffit pas à prouver la lecture. Le modèle consulte les journaux toutes les cinq minutes. Aucun déclencheur périodique de commande.
8. Pour revenir aux lectures antérieures, redéployer health.business.bicep sans propagation et health.journeys.bicep en mode observe. Ce retour conserve les données, les accès et les commandes de démonstration. Il ne supprime aucune ressource.

[Code Playwright](transactions.py) · [Calcul KQL](transactions.kql) · [Définition des signaux](transactions.signals.json) · [Configuration amont du processeur](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/OrderProcessor/appsettings.json)


## Maintenance depuis M03.11

La lecture des tables est gérée uniquement par health.table-access.bicep après création du stockage. Pour un laboratoire arrêté à ce module, choisir le profil journeys. Sur lab01 déjà en M03.11, conserver le profil slo. Un redéploiement du stockage seul préserve les accès.
