# M03.5 · Un client voit-il le bon prix ?

**Planete IT · Contoso Commerce · 19 décembre 2026 · West Europe**

À 19 h 25, heure de Paris, cinq ouvertures successives du catalogue ont affiché la montre Adventurer GPS Watch à 199,99 USD. Les cinq liens pointaient vers la fiche 99. La durée médiane du contrôle était de **371 ms**.

![La montre SOLSTIX et son prix après défilement](screenshots/M035_Carte.jpg)

## 01 · Ce que le navigateur a mesuré

| Départ UTC | Durée | Produit, prix et lien |
|---|---:|---|
| 18:25:11,138 | 378 ms | Conformes |
| 18:25:16,245 | 355 ms | Conformes |
| 18:25:16,898 | 327 ms | Conformes |
| 18:25:17,556 | 407 ms | Conformes |
| 18:25:18,251 | 371 ms | Conformes |

Le chronomètre part avant la navigation et s’arrête à la lecture du texte rendu du lien visible. Le contrôle vérifie ensuite sa destination et la présence de « Sign in ». Le prix se trouve sous la ligne de flottaison initiale. Les onglets distincts partagent un profil et potentiellement un cache.

**Incident de mesure.** À 18:24:42 UTC, la première version cherchait SOLSTIX en majuscules dans le nom accessible, qui contient Solstix. La sonde a expiré après dix secondes. Cette tentative figure séparément au registre. Toutes versions confondues, cinq contrôles sur six ont abouti. Cette expiration ne prouve aucune panne d’eShop.

## 02 · Lire les trois sources ensemble

| Source | Observation | Portée |
|---|---|---|
| Navigateur | 5 affichages conformes en moins de 2 s sur 5 après correction | Un produit et un profil |
| Azure Monitor Health Models | 15 entités Healthy avant et après | Deux lectures du graphe |
| Grafana mémoire | webapp 11 %, catalog-api 15 %, postgres 7 % aux deux lectures | Jauges techniques |
| Grafana, Requests by Status Code | 101, 200, 302 et 304 | webapp, toutes routes, 15 minutes précédant 18:26:19 UTC |

Les relevés à 18:23:56 et 18:25:31 UTC encadrent la recette. Les quatre codes sont des séries agrégées. Aucun code individuel ne peut être attribué à ces cinq navigations. La corrélation est temporelle. Les indicateurs M02 en sessions isolées restent à mesurer sur Azure. Cet échantillon ne permet de conclure ni sur la disponibilité continue ni sur le p95.

## 03 · Décider à partir du parcours

M03.4 avait montré une racine verte malgré quatre entités dégradées. La règle proposée évalue le catalogue à partir du résultat client. Les jauges techniques orientent le diagnostic.

| Lot horaire du pilote isolé | Catalogue | Décision proposée pour la racine métier |
|---|---|---|
| Aucun départ ou rapprochement impossible | Unknown | Suspendre la conclusion et vérifier la collecte |
| Tous les essais conformes en 2 s au plus | Healthy | Aucune dégradation imputable au catalogue |
| Au moins un succès, avec lenteur ou échec | Degraded | Signaler une dégradation et examiner les dépendances |
| Aucun succès sur un lot complet non vide | Unhealthy | Confirmer la sonde et les données avant de déclarer une indisponibilité |

Le panier, le paiement et la commande restent hors périmètre. La racine Azure reste isolée. Aucun déploiement, nouvelle alerte, rôle, signal payant ou changement de seuil. Le calcul du pilote reste local.

## 04 · Rejouer la recette

Depuis le module, avec Python 3.11 ou supérieur, Chrome et Playwright Python 1.56.0, les deux premières commandes testent la logique hors ligne. Seule la dernière contacte le laboratoire.

```bash
python3 -m unittest test_catalog
python3 catalog_fixture.py
# Définir ESHOP_URL dans la session avec l’origine HTTPS de webapp dans lab01.
python3 catalog_probe.py > run.ndjson
```

Le pilote ouvre cinq contextes indépendants. Chaque départ doit correspondre à un résultat. Le succès exige HTTP 200 sur le document final, le bon lien, le nom et le prix visibles avant 10 000 ms. Un succès rapide prend au plus 2 000 ms. Le pilote groupe par heure UTC de départ. Diviser success et fast par n, erreurs et expirations comprises. Sans résumé final ou en cas de perte de télémétrie, suspendre la publication. Conserver le registre localement et publier uniquement les agrégats expurgés.

**Exercice.** Que change un HTTP 200 avec un prix faux ? La sonde attend le prix prévu jusqu’à expiration. Sur cinq départs avec quatre autres succès rapides, les deux ratios valent 4/5 et le lot devient Degraded. Le test simulé utilise un délai raccourci de 1,5 s.

[Mesures](catalog.observed.json) · [Sonde](catalog_probe.py) · [Scénarios simulés](catalog_fixture.py) · [Tests](test_catalog.py)
