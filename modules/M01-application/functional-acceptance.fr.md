# M01.3 — Recette fonctionnelle Azure (19 décembre 2026)

## Contexte

eShop, version amont épinglée à `f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd`, déployé en West Europe dans le groupe dédié au laboratoire. [Déploiement 50488913267](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50488913267) : succès ; les 13 dernières révisions sont prêtes. Le site affiche la marque AdventureWorks. Aucune donnée client réelle.

## Preuves observées dans le navigateur HTTPS

| Cas | Attendu | Observé | Verdict |
|---|---|---|---|
| F01 — Accueil | Catalogue accessible et alimenté | 101 produits, prix visibles | OK |
| F02 — Filtre | Sélection d'une catégorie | Cycling : 9 produits (sur 101), URL filtrée | OK |
| F03 — Détail | Fiche avec prix et description | AeroLite Cycling Helmet, AirStrider, 129,99 USD, description | OK |
| F04 — Accès à l'identité | Redirection vers le formulaire du service identité | Bouton Log in to purchase, formulaire Identity / AdventureWorks et champs utilisateur/mot de passe | OK |
| F05 — Session authentifiée | Connexion et retour à la boutique | Playwright Login réussi | OK |
| F06 — Panier | Ajout, quantité et suppression | Playwright add/update/remove réussi | OK |
| F07 — Commande fictive | Checkout et commande visible dans l'historique | Playwright checkout réussi ; une nouvelle commande dans l'historique | OK |
| F08 — Tableau de bord | Accès protégé, télémétrie exploitable | Portail Azure : Aspire Dashboard « Not yet active (set up) » ; environnement Succeeded | À préparer (M02) |

Les tests locaux de référence sont indépendants : 127 tests serveur et quatre parcours Playwright réussis ([run local](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50394356544)). Ne pas transposer ces résultats au cloud.

## Point de sécurité

Le formulaire Identity affiche les comptes de démonstration prédéfinis et indique leur mot de passe public. Réserver cette configuration à une courte session de laboratoire avec données fictives. Ne pas publier l'origine active, de mot de passe, de cookie, de jeton ou de trace dans ce rapport. Ne jamais utiliser un compte ou une carte bancaire réelle.

## Recette automatisée complémentaire

Après fusion, lancer manuellement **M01 Azure functional smoke** sur main.
- Entrer l'origine HTTPS de la boutique du groupe dédié (sans chemin) et `TEST-DEMO-M01`. Le lancement confirme que le site est le laboratoire autorisé, que son utilisateur de démonstration peut être modifié et qu'une commande fictive peut être créée ; ne pas utiliser une boutique tierce ou de production.
- Un seul worker, aucun retry automatique. Le test panier vide le panier du compte de démonstration et le test checkout ajoute une commande fictive à son historique. Ne pas relancer à l'aveugle si un échec survient après l'envoi.
- Le workflow réutilise les tests de la version amont et le résumé agrégé existant. Aucun login Azure, aucune création de ressource ; les seuls changements applicatifs sont la session, le panier et la commande de démonstration.
- Examiner le résultat agrégé (4 parcours requis, 0 inattendu, 0 instable, 0 ignoré). Ajouter le lien d'exécution et le verdict au journal.
- Si le laboratoire est expiré, reporter la recette au prochain redéploiement explicite. Le nettoyage manuel reste prévu avant 15 h 30 Paris ; ne pas prolonger la fenêtre pour les tests. La limite de 20 EUR n'est pas un arrêt automatique.

## Exécution cloud confirmée — 19 décembre 2026 à 14 h 17 Paris

- [Exécution 50492008292](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50492008292), commit `d8069b6527914683d5f18cc839a88852ee125b12` (PR #10 fusionnée).
- 4 tests attendus, 0 inattendu, 0 instable, 0 ignoré ; `gate_passed: true`.
- Les quatre parcours requis sont confirmés : navigation catalogue/détail, connexion, ajout/modification/suppression du panier, commande fictive et vérification de l'historique.
- [Artefact agrégé 17311960125](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50492008292/artifacts/17311960125).
- Contrôle portail : Aspire Dashboard non activé ; son activation et la validation de la protection/télémétrie sont à préparer pour M02. Aucune modification du paramétrage Azure pendant ce contrôle.

## Conclusion

Recette applicative M01.3 réussie (7/7 contrôles applicatifs). G4 reste partiel pour le volet tableau de bord/observabilité. G5 reste ouvert : le laboratoire est conservé à la demande de Michel jusqu'à 15 h 30 Paris. Nettoyage et dépenses différées non vérifiés.
