# M03 • Journal du 19 décembre 2026

1. Référence de départ — [fusion M02.4](https://github.com/hubertmichel/agentic-application-reference-model/commit/1ce812e7eed5a483c85edae9dcdf4a663b5bc855). Lecture des sources M01 et M02 sans nouvelle collecte.
2. M03.0 — Délimitation des preuves. La révision de référence est celle du code eShop. L’état présent du laboratoire reste inconnu.
3. M03.1 — Génération du manifeste et du schéma. Les 13 identifiants déclarés sont uniques et triés. Les relations restent dans la carte M02.
4. Recette locale — Neuf tests Python réussis. Vérification complémentaire avec jsonschema Draft 2020-12 du schéma et du manifeste. Rejet de trois variantes contenant une action, un champ supplémentaire ou une santé déclarée à tort.
5. Intégration — Le workflow M03 contrôle les deux fichiers générés et exécute les tests sur les PR concernées. Consulter les résultats GitHub avant fusion.
6. Suite — Référencer les 25 relations M02 dans M03.2 et contrôler leurs extrémités. Conserver la distinction entre relations déclarées et opérations observées.

## M03.2 • 19 décembre 2026

1. Construction des 25 relations à partir du manifeste contrôlé et de la carte M02. Vérification des extrémités, des doublons et de la provenance.
2. Simulation PostgreSQL hors ligne. Cinq dépendances directes et quatre indirectes. Aucune panne provoquée.
3. Production d’une projection ARM du catalogue et d’un tableau Grafana à deux panneaux. Les deux variantes restent à valider sur les services cibles.
4. Recette reproductible dans le guide. La prochaine étape M03.3 devra distinguer état inconnu, signal périmé et panne constatée.

## Recette M03.2b et M03.2c • 19 décembre 2026

- [Grafana 12.3.2 sur runner temporaire](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50507424168/job/155844132193) — import et requêtes TestData réussis après correction de l’attente au démarrage. Deux panneaux de 13/25 et 10/9 nœuds/liens. Rendu visuel non contrôlé.
- Azure Monitor Health Models — modèle hm-aarm-m03-weu-lab01 en West Europe, sans identité managée. Déploiement ARM JSON CustomDeployment-20261219172028 terminé avec huit opérations Succeeded. Le portail a validé le modèle avant création. Aucune simulation what-if distincte n’est attestée.
- Designer — quatre liens vérifiés dans le sens racine → Catalogue eShop → webapp → catalog-api → postgres. Impact Suppressed sur Catalogue eShop, Standard sur les trois composants techniques. Racine Unknown sans signaux. Aucune panne ni propagation dynamique testée.
- Transition Bicep — conservation des noms, coordonnées et impacts. Réutilisation du modèle existant. Les prochains déploiements suivent la [procédure](views.fr.md). Ce changement de source ne redéploie pas Azure.

## 19 décembre 2026 · M03.2d · Comparatif illustré

- Après fusion de la PR #21, consultation du Designer Azure et de la règle Suppressed du catalogue en lecture seule. Deux captures cadrées sans en-tête de compte.
- Le premier rendu Grafana coupait deux nœuds. Ajustement de la hauteur par panneau et ajout du contrôle des coordonnées des libellés.
- [Recette Grafana 12.3.2](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50515361066/job/155868677914) sur instance éphémère. Vérification visuelle des deux PNG après les tests API et navigateur. Les captures sont versionnées dans le [comparatif](comparison.catalog.fr.md).
- Décision proposée pour M03.3 — mesurer le parcours Catalogue, puis comparer le résultat aux dépendances candidates. Aucune panne injectée ni opération de déploiement.

## 19 décembre 2026 · M03.2e · Extension eShop

- Conservation de la branche Catalogue et des huit ressources initiales. Ajout dans le Bicep de dix composants, de 23 dépendances et de quatre rattachements directs à la racine.
- Contrôles de couverture, cycles, identifiants, propagation et compilation dans M03 awareness. Les captures M03.2d restent celles du modèle initial.
- [Recette complète](health.fr.md) à effectuer dans Azure. Le différentiel attendu de 37 créations provient de la comparaison des modèles hors ligne. Aucune simulation Azure ni création attestée à ce stade.

## 19 décembre 2026 · M03.2e · Recette Azure après fusion de la PR #23

1. Vérification du commit da3f330 et de la [parité Bicep et ARM](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50516119541/job/155870877376). Après actualisation du Designer, 5 entités et 4 relations correspondaient au catalogue initial.
2. Comparaison des noms et des couples parent-enfant. Extraction des 37 ajouts de la référence ARM contrôlée par la CI. Retrait des dépendances de déploiement vers les ressources préexistantes, sans changer les liens fonctionnels. Paramètres limités au modèle et à la racine lab01. Validation du portail sans simulation ARM what-if distincte.
3. Déploiement incrémental CustomDeployment-20261219182203 en West Europe. Les 37 noms attendus figurent chacun une fois dans les opérations Succeeded. Aucun nouvel accès, signal ou mécanisme d’alerte.
4. Inventaire du Designer et comparaison des 25 couples techniques aux CSV du panneau général et au graphe AARM. Aucun écart. Vérification visuelle de Suppressed sur basket-api. Les PNG du [run Grafana](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50516119541/job/155870935837) sont identiques aux captures précédentes.
5. [Relevé expurgé](deployment.eshop.json) et [comparatif actualisé](comparison.fr.md). Pour une nouvelle exécution complète, attendre zéro changement fonctionnel. La santé du service reste à mesurer.
