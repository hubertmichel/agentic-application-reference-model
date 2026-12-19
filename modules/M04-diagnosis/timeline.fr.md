# M04.2 — Reconstituer une chronologie distribuée

Planete IT · Michel Hubert · [M04.1](README.fr.md)

## 1. Deux dossiers à ne jamais fusionner

L'incident historique M03.12 est une simulation. La recette M03.14 a rapporté des agrégats mémoire mais pas de traces distribuées. La requête Log Analytics a été refusée. Le module M02 documente que le dashboard Aspire n'a pas été activé et que la corrélation des traces n'a pas été mesurée. Il n'existe donc pas de trace indépendante attestée pour la fenêtre 21:11–21:16 UTC : [entrée historique](timeline.historical.input.json), [sortie sans export](timeline.historical.json). Zéro span disponible ne signifie pas zéro activité.

M03.9 est un autre essai : cinq paiements fictifs observés, maximum navigateur 157,502 s, délai incluant le polling et la fin des autres commandes. Ce maximum ne mesure pas un temps interne de paiement. Le relevé [M03.9](../M03-awareness/results39.fr.md) ne doit pas être joint rétroactivement à M03.12.

L'[entrée d'atelier synthétique](timeline.synthetic.input.json) est explicitement inventée, avec un trial distinct et sans empreinte d'incident. Sept spans, quatre alias de trace, trois liens parent/enfant et deux liens asynchrones. Le lien du dernier contrôle de statut n'est pas attesté. Aucun événement eShop réel, ordre ou paiement n'a été provoqué.

## 2. Interpréter le temps

| Élément | Atelier uniquement | Interprétation |
|---|---:|---|
| SEND ordering-api → PROCESS order-processor | 59 650 ms | Différence des horodatages fin/début, pas un temps de file mesuré |
| SEND order-processor → PROCESS payment-processor | 600 ms | Même limite |
| PROCESS payment-processor | 2 500 ms | Durée du span synthétique |
| READ_STATUS | 300 ms | Aucun lien attesté avec les spans précédents |

Les parentages sont intratrace, les links peuvent franchir une frontière de trace. Ne pas traiter l'ordre chronologique des spans ou un lien comme une cause racine. Sans horloges vérifiées et contexte métier confirmé, ne calculer ni chemin critique, ni délai réellement imputable au bus. Un écart négatif est signalé comme incertitude d'horloge ou chevauchement ; une référence manquante reste inconnue, notamment avec échantillonnage.

## 3. Atelier local reproductible

Dans ce dossier, Python 3.10+ :

    python3 timeline.py
    python3 timeline.py --capture timeline.synthetic.input.json
    python3 -m unittest -v

Comparer les sorties aux deux JSON versionnés. Refaire sur des copies : supprimer la cible d'un link ; constater une référence manquante. Modifier un trial ou rattacher un span au dossier historique ; constater le rejet. La fenêtre historique reste les cinq minutes précédant le déclenchement même sans aucune mesure mémoire. Le trial m0312-fast-offset est réservé indépendamment du diagnostic fourni. Le décodage refuse les clés JSON dupliquées à toutes les profondeurs. Inverser les bornes d'un span ; constater le rejet. Un écart négatif entre deux spans liés reste une différence d'horodatages, pas une durée de transit. Aucun identifiant réel d'ordre, message, utilisateur, opération ou ressource ne doit être publié.

## 4. Préparer une collecte indépendante Azure/OTel

**Non exécutée.** Avant un nouveau pilote, vérifier dans le portail les ressources existantes, l'instrumentation, la destination OTLP, les tables et l'accès en lecture seul. Ne pas activer Aspire Dashboard, créer un workspace ou Application Insights, ni attribuer un rôle pour contourner un refus. Exiger une fenêtre de cinq minutes maximum, un budget approuvé et une autorisation distincte pour tout nouvel essai. Ne pas relancer de transaction ambiguë. Préférer une capture déjà disponible ou un parcours isolé de lecture pour valider l'instrumentation ; une nouvelle commande/paiement fictif demande sa propre validation.

- [AppRequests](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/apprequests) et [AppDependencies](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/appdependencies) exposent des attributs de corrélation Application Insights. Le [gabarit KQL](timeline.capture.kql) ne retourne rien sans fenêtre et listes privées approuvées. Fournir au maximum six couples privés explicitement approuvés (ApprovedResourceId, ApprovedRole), pas deux listes indépendantes. Le résultat privé conserve _ResourceId pour vérifier chaque couple avec AppRoleName ; retirer ces identifiants avant normalisation et publication. Vérifier la présence des tables et le mapping des rôles. Si table absente, accès refusé ou 501 lignes retournées, arrêter ; ne pas supposer que la collecte est exhaustive. Ne pas exporter de payload, dimensions libres, URL, IP ou identité. Les identifiants de corrélation restent dans la session privée ; pseudonymiser avec un mapping éphémère et cohérent, ne publier que les alias.
- [OpenTelemetry : spans de messagerie](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/) et [modèle de traces](https://opentelemetry.io/docs/specs/otel/trace/data-model/) distinguent links et parentage. Le KQL ne restitue pas les links OTel ni la corrélation métier complète ; collecter les links uniquement via une source qui les expose réellement, avec la même frontière d'autorisation. Ne pas fabriquer de lien à partir d'une proximité temporelle.
- Normaliser manuellement une seule transaction isolée, avec alias xNN, tNN, sNN, bornes UTC et phases contrôlées. Vérifier les horloges, la provenance, l'échantillonnage et les limites de visibilité. Maintenir les données sources privées. Un export normalisé OPERATOR_NORMALIZED_EXPORT est une preuve rapportée non attestée ; il ne certifie pas l'identité de la transaction.
- La sortie conserve rootCause, customerImpact et criticalPath à null, executionAuthorized à false et allowedActions vide. Les empreintes lient les dossiers mais ne signent pas les preuves. Le dépôt ne contient qu'un atelier et un protocole, pas un collecteur connecté.

## 5. Coûts et nettoyage

Zéro appel Azure, zéro nouvelle ressource, aucune permission modifiée. Les scripts ne lisent que les JSON locaux et ne consomment que le temps CI. Retirer les copies temporaires après l'atelier ; conserver les preuves versionnées. Vérifier préalablement les frais des consultations Azure et de la télémétrie avant tout nouveau pilote ; les frais courants M03.14 restent séparés.

**M04.3 :** double RCA technique/systémique à partir de faits, indices, hypothèses réfutables et preuves manquantes. La chronologie seule ne suffit pas à valider une cause.
