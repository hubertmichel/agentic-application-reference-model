# M01 v0.2 — Gate G3 : décision de déploiement Azure

**État au 19 décembre 2026 : NO-GO temporaire (pas de déploiement).** Ce document n'accorde aucun droit ni budget additionnel.

## Résultats vérifiés

| Contrôle | Résultat |
|---|---|
| Baseline locale | 127/127 tests serveur, 4/4 parcours Playwright ; [run corrigé](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50394356544) |
| Preview Azure hors ligne | [run 50397139068](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50397139068) / artefact 17272005779 |
| OIDC | [run 50458791976](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50458791976) : success ; Reader sur groupe vide dédié |
| Quota régional ACA | Portail Azure, 19/12/2026, abonnement Sponsorship approuvé, West Europe : Managed Environment Count 1/20, soit 19 disponibles |
| Quota CPU du futur environnement | À vérifier lors du bootstrap d'infrastructure ; ne pas démarrer les apps si < 7,5 vCPU disponibles (prévoir également marge de révision) |

## Inventaire de référence

Le profil Azure uniquement est appliqué au SHA eShop figé. 13 Container Apps : 11 × (0,5 vCPU, 1 Gio), 2 × (1 vCPU, 2 Gio ; PostgreSQL et RabbitMQ), min=max=1 **par révision** ; 7,5 vCPU, 15 Gio. Trois ingress externes (webapp, identity-api, mobile-bff). ACR Basic, ACA Consumption, Log Analytics PerGB2018, identité managée et attribution de rôle, composant .NET Aspire. Les ressources répétées dans les modules imbriqués ne doivent pas être comptabilisées en double. L'environnement n'est pas une production, aucune donnée réelle. Le dimensionnement est vérifié hors ligne, pas la santé des services ni la capacité réelle. Interdire les révisions multiples actives ; les chevauchements transitoires doivent être chiffrés.

## Chiffrage à finaliser — fenêtre totale proposée de 2 h

Plafond autorisé : 20 EUR. Seuil de décision recommandé : estimation prudente (incluant coûts accessoires et taxes applicables) ≤ 10 EUR, pour laisser une marge de 10 EUR. Pas de crédit gratuit supposé disponible, même pour Sponsorship.

| Poste | Hypothèse / formule | Tarif ou résultat |
|---|---|---|
| ACA CPU actif | 7,5 × 7 200 s = 54 000 vCPU-s | 0,000034 USD/s → 1,836 USD |
| ACA RAM active | 15 × 7 200 s = 108 000 Gio-s | 0,000004 USD/Gio-s → 0,432 USD |
| HTTP | scénario 100 000 requêtes externes, non garanti | 0,05105 EUR |
| ACR Basic | provisionner 1 jour entier en réserve | 0,1519 EUR |
| ACR stockage excédentaire | volume effectif × temps | 0,0912 EUR/GB/mois |
| ACR tâches | vCPU-s de build si ACR Tasks, hors franchise, scénario 4 vCPU × 2 h | 2,88 EUR si ce mode de build était utilisé |
| Log Analytics | scénario 1 GB d'ingestion facturable, non garanti | 2,7255 EUR |
| Réseau / egress / stockage / rétention / autres | déterminer à partir du plan réel et des limites | à compléter |
| Révisions, retard de suppression, taxes | marge supplémentaire, coût complet à revoir | à compléter |

Source : [Azure Retail Prices API](https://prices.azure.com/api/retail/prices), artefact du 18/12/2026 à 22:01 UTC, région West Europe, EUR. Les compteurs CPU/RAM actifs sont retournés à zéro, ce qui n'est **pas** une preuve de gratuité. Le nouveau workflow public `M01 Azure retail rates (public only)` demande des tarifs USD si les unités EUR ne sont pas positives ; il vérifie les compteurs d'activité, SKU Standard, unité par seconde et région. [Run tarifaire 50466463013](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50466463013), 19/12/2026 08:40 UTC : quatre tests et récupération réussis (artefact 17301645395). Les taux USD positifs sont confirmés ; données publiques conservées dans `evidence/2026-12-19-retail-rates.json`. Le taux [BCE du 18 décembre](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html) est 1 EUR = 1,0704 USD. Le compute ACA actif pendant deux heures (une seule révision par app) est de 2,268 USD / 1,0704 = **2,12 EUR** hors taxes, sans franchise. Arrondir ce poste à **2,50 EUR** pour l'enveloppe prudente, et chiffrer séparément les chevauchements de révision. Le sous-total des scénarios CPU/RAM, HTTP, ACR Basic, build et ingestion = **8,31 EUR** en retenant 2,50 EUR pour le compute. Ce sous-total n'inclut ni stockage excédentaire, ni réseau, ni autres services, ni taxes/rétention, ni coûts de retard. Confirmer les postes restants via le [calculateur officiel](https://azure.microsoft.com/pricing/calculator/). Interdire toute estimation complète tant que des postes demeurent inconnus. Les scénarios de consommation ne sont pas des plafonds automatiques.

## Chemin de déploiement à préparer et valider

1. Tarifs actifs confirmés ; finaliser les postes de coût restants et vérifier les quotas restants ; pas de crédit gratuit pris en compte.
2. Préparer le chemin Aspire natif vers le groupe **précréé** `rg-aarm-m01-weu-lab01`. Le modèle publié inclut une création de groupe à portée abonnement et une attribution de rôle pour l'identité ; revoir le provisioning pour qu'il reste à portée groupe, ou isoler manuellement les opérations RBAC nécessaires. Ne jamais promouvoir `aarm-m01-preview`. Ne pas accorder de Contributor/Owner à l'abonnement. Tant que le chemin adapté n'est pas testé, **ne pas exécuter aspire deploy**.
3. Revue du plan complet et de l'identité de déploiement séparée, avec approbation du propriétaire. Valider le plan au scope groupe, par validation ARM/what-if (une permission de validation distincte peut être nécessaire ; aucun droit n'est accordé par ce document).
4. Une fois G3 validé et les permissions explicitement approuvées, bootstrap sous surveillance, vérifier le quota du nouvel environnement, puis démarrer les apps. Refuser toute divergence de SKU ou d'étendue ; contrôler le mode de révisions, la limitation des logs et l'exposition externe, protéger le dashboard. Délai absolu prévu, nettoyage compris ; aucun nouveau développement ni redéploiement non chiffré.
5. Tests fonctionnels : catalogue, session, panier, commande fictive, historique. Preuves anonymisées et état des 13 apps ; ne pas déclarer la réussite sans santé et tests.
6. Arrêter tôt pour garder un délai de suppression ; vérifier l'exclusivité du groupe et demander confirmation avant destruction. Contrôler absence de ressources résiduelles et recueillir ultérieurement le coût observé. En cas d'échec de provisionnement : arrêter et nettoyer les ressources partielles.
7. Actualiser le journal et les critères G0–G5, puis seulement passer à M02.

Les budgets Azure sont des alertes, pas des disjoncteurs financiers : [Microsoft Learn — budgets](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets). Les quotas régionaux et ceux de l'environnement sont distincts : [Microsoft Learn — ACA quotas](https://learn.microsoft.com/azure/container-apps/quotas). Facturation : [Microsoft Learn — ACA billing](https://learn.microsoft.com/azure/container-apps/billing).

## Candidat v0.3

Le [conducteur de déploiement isolé](azure-lab/deployment-candidate.fr.md) prépare la séparation bootstrap / déploiement eShop et la réutilisation des fondations via Aspire. Ne pas exécuter avant réussite des nouveaux checks, contrôle de coût complet, quotas et accord explicite. Le Reader reste inchangé. Le run tarifaire 50466607319 a reçu HTTP 429 ; aucune nouvelle mesure n'en est issue. Les tarifs précédents sont datés et archivés, et le workflow live devient manuel.
