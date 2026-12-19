# M03.7 · Cinq réponses HTTP 200, un prix incorrect

**Planete IT · Contoso Commerce · 19 décembre 2026 · West Europe**

La racine eShop est passée à **Degraded** alors que les treize applications restaient vertes. Le changement de prix était simulé dans la requête KQL. Azure Monitor Health Models a réellement propagé la dégradation et Grafana a affiché les compteurs correspondants.

## Ce que l’opérateur a vu

| Observation | Avant | Simulation | Après restauration |
|---|---|---|---|
| Impact de la branche métier | Suppressed | Standard | Suppressed |
| Catalogue · produit et prix | Unknown | Degraded | Unknown |
| Racine eShop | Healthy | Degraded | Healthy |
| Parcours technique du catalogue | Healthy | Healthy | Healthy |
| Applications saines | 13/13 | 13/13 | 13/13 |
| Grafana · conformité | Inconnu | 80 % | Inconnu |

![La racine et le signal métier sont orange. Les dépendances techniques restent vertes.](screenshots/M037_Azure.jpg)

La branche métier est reliée directement à la racine. Elle ne modifie pas les mesures de mémoire des applications. Avec un impact Standard, son état se transmet au parent. Grafana lit les mêmes compteurs indépendamment du graphe. Il ne calcule pas l’état de la racine.

## Décomposer les 80 %

![Grafana pendant la simulation. Cinq HTTP 200, quatre contrôles conformes.](screenshots/M037_Lot.jpg)

Le troisième lot de M03.6 comptait cinq réussites en deux secondes au plus. Pour cet exercice, la requête remplace la source par une ligne temporaire. Elle conserve les cinq HTTP 200 et le maximum historique de 1 237 ms. Elle réduit à quatre le nombre de succès et de succès rapides. Le score calculé vaut 1. Les 58 secondes affichées mesurent l’âge du scénario à la lecture.

La cinquième visite est supposée présenter un prix incorrect. Les agrégats ne permettent pas d’en identifier la cause. Le test valide le traitement d’une non-conformité déjà détectée. Pour tester la détection elle-même, il faudrait présenter au navigateur une page de test au prix erroné. Aucun prix eShop n’a changé, aucune visite n’a été lancée et aucune ligne fictive n’a été ingérée.

## Retour à l’état initial

![La racine est verte et la branche métier est grise après restauration.](screenshots/M037_Retour.jpg)

À 20 h 22 min 28 s, heure de Paris, Azure a lancé le déploiement 20261219202228. À 20 h 23 min 03 s, le déploiement 20261219202303 a engagé la restauration. Les 35 secondes séparent les deux lancements. Le délai exact de propagation n’a pas été mesuré.

Dans la fiche du catalogue, Azure indique de nouveau **Suppressed** et « Log query returned no rows ». Les six panneaux affichent « Inconnu ». Le dernier lot réel a dépassé la fenêtre de quinze minutes. Une racine verte ne suffit donc pas à confirmer le prix actuellement affiché.

## Reproduire l’exercice dans lab01

1. Vérifier la référence M03.6, les 16 entités, l’absence d’alerte dépendant du changement et le périmètre autorisé. Reporter le test si une collecte est active ou si la définition du tableau a changé.
2. Exécuter `python3 -m unittest test_rehearsal` puis `az bicep build --file health.rehearsal.bicep`. Conserver les fichiers KQL et le JSON Grafana v2 dans le même dossier. Les tests comparent les relevés archivés hors ligne.
3. En mode incrémental dans rg-aarm-m01-weu-lab01, reprendre workspaceName et authenticationSetting du déploiement métier. Valider d’abord phase=restore, puis phase=simulate avec started au format UTC ISO 8601. Vérifier que seules l’entité aarm-catalog-synthetic et la définition default du tableau métier sont ciblées.
4. Activer simulate. Actualiser le graphe en mode Latest et recharger Grafana. Relever les deux états dégradés, les quatorze états sains et les six valeurs. Si une autre entité change, restaurer immédiatement.
5. Exécuter restore dès le relevé, même en cas d’échec ou de résultat partiel. L’expiration de la ligne KQL après quinze minutes ne rétablit ni le tableau ni le mode Suppressed. Contrôler les deux déploiements, l’impact, le titre et la fraîcheur des données.

**Question d’atelier.** L’équipe doit-elle redémarrer catalog-api ? Les signaux techniques n’indiquent ici aucune cause de ce type. Vérifier d’abord la référence tarifaire, la page délivrée et la date de collecte.

[Relevés complets](rehearsal.observed.json) · [Modèle Bicep](health.rehearsal.bicep) · [Scénario KQL](rehearsal.kql) · [Tests](test_rehearsal.py)
