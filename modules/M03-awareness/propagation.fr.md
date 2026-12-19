# M03.4 · Quatre entités orange, un catalogue disponible

**Planete IT · Contoso Commerce · West Europe · 19 décembre 2026**

Un client peut-il encore voir le prix d’une montre quand le graphe du catalogue passe à l’orange ? Sur les deux rechargements effectués pendant l’essai, eShop a affiché Adventurer GPS Watch à 199,99 USD parmi 101 produits. Le changement portait sur la règle de santé de catalog-api. Aucune panne n’a été injectée.

## 01 · Prévoir le résultat

Dans le graphe Azure, suivre les dépendances depuis webapp et mobile-bff vers catalog-api. Si le signal mémoire de cette API se dégrade, quelles entités devraient changer de couleur ? La racine permet-elle de détecter cette situation ?

![Avant le test, les quinze entités sont saines](screenshots/M034_01.jpg)

## 02 · Comparer la prédiction au graphe

![Pendant le test, quatre entités orange et onze vertes](screenshots/M034_02.jpg)

La mémoire de catalog-api franchit le seuil expérimental de 1 %. Son impact Standard transmet cet état à webapp et mobile-bff. L’état de webapp remonte à Catalogue eShop. Les deux branches qui atteignent la racine, Catalogue eShop et mobile-bff, ont un impact Suppressed. Elles peuvent donc apparaître dégradées tout en laissant la racine verte. PostgreSQL reste sain, car il se trouve en aval de l’API.

**Décision d’exploitation.** Examiner le premier signal local dégradé et vérifier le parcours avant de redémarrer un service. Ici, le changement de seuil explique l’écart. Une racine verte seule ne garantit pas que tous les parcours fonctionnent.

## 03 · Lire les jauges et le parcours

![Les treize mesures Grafana chargées pendant l’essai](screenshots/M034_04.jpg)

Grafana conserve ses seuils de 80 et 90 %. À 15 % de mémoire, catalog-api reste verte dans ce tableau. La capture reprend les valeurs chargées pendant l’essai, juste après la demande de restauration. Le graphe Azure applique la règle temporaire et calcule les impacts entre entités.

| Heure de Paris | Seuil | Entités dégradées | Mémoire API | Produit et prix visibles |
|---|---:|---:|---:|---:|
| 18 h 58 min 16 s | 80 % | 0 | 14 % | 398 ms |
| 19 h 02 min 14 s | 80 % | 0 | 15 % | 506 ms |
| 19 h 02 min 51 s | 1 % | 4 | 15 % | 310 ms |
| 19 h 03 min 00 s | 1 % | 4 | 15 % | 260 ms |
| 19 h 03 min 40 s | 80 % | 0 | 15 % | 418 ms |

Le premier passage utilise une navigation, les suivants un rechargement du même navigateur. Le chronomètre inclut la commande et la vérification du lien visible. Les trois vues sont lues successivement. À 19 h 02 min 51 s, seules cinq jauges étaient chargées. Le relevé suivant couvre les treize. Les valeurs manquantes sont omises.

Ces cinq observations ponctuelles ne permettent de calculer ni disponibilité continue, ni p95, ni taux d’erreur HTTP. Le navigateur n’a pas fourni les codes HTTP. Pour le prochain essai, relever le statut du document et le temps jusqu’au produit dans des sessions anonymes distinctes. Compter chaque tentative, y compris les expirations.

## 04 · Vérifier la restauration

![Après restauration, les quinze entités sont saines](screenshots/M034_03.jpg)

1. Relever les seuils dans Designer, l’état des quinze entités dans Graph et les jauges du tableau aarm-m03-eshop-memory-lab01. Préparer et valider la restauration avant toute modification autorisée.
2. L’éditeur de métriques ayant expiré, nous avons utilisé le modèle compilé de health.signals.bicep en limitant sa liste à catalog-api et en conservant l’authentification existante. Les deux validations du portail ont porté sur une seule entité, dans rg-aarm-m01-weu-lab01. Aucune simulation what-if distincte.
3. Déploiement incrémental CustomDeployment-20261219190223 à 19 h 02 min 23 s. Seul le seuil Degraded passe à 1 %. Actualiser Graph en mode Latest, puis vérifier Grafana et le lien produit. Restaurer dès observation, même si les résultats sont incomplets.
4. Déploiement de restauration CustomDeployment-20261219190319 à 19 h 03 min 19 s. Les demandes sont espacées de 56 secondes. Cet intervalle ne mesure pas le délai exact de propagation. Après rechargement du Designer, les seuils lus sont 80 et 90 %. Aucun rôle, signal ou alerte ajouté.
5. Pour vérifier hors ligne, exécuter `python3 -m unittest test_propagation` dans le dossier du module. Le test compare les états observés aux relations du laboratoire et aux impacts des composants. Le Bicep habituel reste inchangé et cible les treize applications.

[Relevés horodatés](propagation.json) · [Test hors ligne](test_propagation.py)
