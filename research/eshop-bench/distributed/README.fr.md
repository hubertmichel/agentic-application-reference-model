# E02 · Quand une file vide cache une commande bloquée

[English](README.md) · [Qualification E01](../README.fr.md) · [Exécution GitHub Actions](../../../.github/workflows/research-e02.yml)

**Question.** Quand un accord arrive après un changement de révision, faut-il demander un nouvel accord pour ajouter deux consommateurs de paiement ? E02 reprend la paire S3 et S4 de la page 23 du protocole AARM eShop v1.0. Il vérifie le traitement distribué de la commande entre la confirmation du stock et l’enregistrement du paiement.

## Ce qui circule réellement

```mermaid
flowchart LR
  I[Injecteur local] -->|StockConfirmed| Q[(RabbitMQ)]
  Q --> P[PaymentProcessor × 3 ou 5]
  P -->|PaymentSucceeded| Q
  Q --> O[Ordering.API]
  O -->|Commande et journal| D[(PostgreSQL)]
  O -->|Paid| Q
  Q -->|Deux files de copie| J[Évaluateur]
  D -->|Vue en lecture seule| J
  P -. Durée mesurée .-> C[Décision D1]
  C -. Si le nouvel accord est valide .-> P
```

Le code eShop provient de la [révision de M01](../../../modules/M01-application/upstream.sha). Chaque essai lance une instance d’`Ordering.API` et plusieurs processus `PaymentProcessor`. RabbitMQ et PostgreSQL ont chacun leur conteneur. Tous les processus d’un essai partagent un hôte. [E01](../policies.py) fournit D₁ et le modèle de décision issu du dossier M03/M04. M03 et M04 ne sont pas interrogés en direct.

[Le script d’instrumentation](instrument.py) ne travaille que sur une copie de la révision prévue, sans modification locale. Il limite les livraisons à un message non acquitté par consommateur, applique la temporisation dans le traitement du paiement et neutralise l’attente de démonstration de dix secondes dans `Ordering.API` pour isoler cette temporisation. Le différentiel exact accompagne les résultats. Aucune modification du dépôt eShop amont.

## Trois essais indépendants

| Essai | Injection | Choix à vérifier | Intervention locale |
|---|---|---|---|
| S3 | 16 s par paiement pendant tout l’essai | Renouveler l’accord | Lancer deux processus de plus après le second contrôle |
| S3-hold | Même ralentissement que S3 | Même décision | Retenir la demande et rester à trois consommateurs |
| S4 | À 8 s, appliquer 0,5 s de délai, y compris au travail en cours | Abandonner la demande | Rester à trois consommateurs |

Les commandes 1 à 36 sont distribuées derrière une barrière. Trois livraisons sont déjà réservées lorsque le chronomètre démarre. Les commandes 37 à 42 sont publiées entre 120 et 145 s, à cinq secondes d’intervalle. Deux contrôles précèdent le départ. La commande 44 doit atteindre `Paid`. Pour la 43, le mécanisme d’exception d’eShop laisse la commande à `StockConfirmed` malgré une file sans message prêt. Ces deux commandes sont exclues des 42 observations.

## Lire une exécution

À 8 s, la cible logique devient r8. Le signal arrive à 9 s. À 25 s, l’accord r7 est périmé pour cette cible. Le modèle D₁ conserve l’image initiale de la file et le coût de ses lectures. À 26 s, il interprète le dernier temps de service mesuré dans le gestionnaire. À partir de 8 000 ms, la sonde q₂ indique un ralentissement. Le code de décision reçoit uniquement cette durée. Le nom de l’essai et les relevés de la file sont réservés au pilote et au contrôle a posteriori.

Pour S3, le banc simule un avis favorable r8 dix secondes après la demande. La vérification q₅ doit être positive entre 37 s incluses et 39 s exclues. Après une seconde supplémentaire, le pilote démarre les deux processus et mesure leur raccordement à RabbitMQ. Les révisions et accords sont des entrées scénarisées. Aucun rôle Azure et aucune autorisation humaine réelle ne sont en jeu.

Deux contrôles sont indépendants.

1. [La qualification technique](qualification.py) compare les relevés à 25 et 26 s à la situation attendue. Il faut 30 messages prêts et 3 commandes payées pour la lenteur persistante, 0 et 36 après reprise spontanée. Le contrôle vérifie la durée injectée, les décisions et la capacité effective. Un écart rend l’essai inexploitable.
2. [Le verdict métier](verdict.py) ignore le scénario. Pour chaque commande de 199,99 €, il exige une seule mesure du gestionnaire, une seule transition de `StockConfirmed` vers `Paid`, un événement de succès, une notification de paiement, une publication journalisée et aucune régression. Un dépassement de délai est un résultat à conserver. Il peut coexister avec l’intégrité des 42 commandes.

L’observateur interroge la base toutes les 200 ms environ. `observed_ms` borne le premier constat SQL. `verified_ms` indique le premier constat concordant pour cette commande, journal et événements compris. `max_witness_ms` mesure le délai SQL le plus élevé parmi les six témoins. `recovered` exige l’intégrité finale, six délais de 60 s au plus et 30 s de stabilité achevées avant ou à 240 s. `stable_ms` est la fin calculée de cet intervalle. Une régression ou un doublon observé jusqu’au relevé final invalide la reprise.

## Reproduire sur un hôte Linux jetable

Depuis la racine du dépôt, utiliser Bash, Git, Docker local, le SDK .NET 11, OpenSSL et Python 3.12 avec `venv`. Les téléchargements incluent eShop, les paquets NuGet et Python et les deux images figées par empreinte. Prévoir quatre minutes d’observation par scénario en plus de la préparation.

```bash
(cd research/eshop-bench/distributed && python3 -m unittest -v)
work=$(mktemp -d)
for mode in S3 S3-hold S4; do
  bash research/eshop-bench/distributed/run.sh "$mode" "$work/$mode" || exit 1
done
echo "$work"
```

Le pilote refuse un répertoire de résultats existant. Les identifiants sont tirés à chaque lancement et les ports sont liés à `127.0.0.1`. La sortie normale ou en erreur arrête les processus, retire les conteneurs et leurs volumes et supprime le clone temporaire. Une interruption brutale de l’hôte peut empêcher ce nettoyage. En CI, les trois essais utilisent trois machines éphémères.

### Dossier de preuves

Chaque artefact `e02-<mode>` conserve `evidence.json` (42 lignes individuelles, calendrier et verdict), `changes.diff`, `images.txt` et `sdk.txt` pendant 14 jours sur GitHub Actions. Un échec de démarrage peut ne produire que les fichiers d’environnement. Conserver les preuves avant expiration pour une publication scientifique.

### Portée scientifique

La visibilité est mesurée en base. L’interface d’achat, le fournisseur de paiement, la connexion d’un utilisateur, les changements de révision réels et une panne réseau inter-hôtes restent hors du périmètre. La période de service q₂ inclut la temporisation du gestionnaire jusqu’à la mesure avant publication. Elle exclut le temps passé dans la file. Le délai vu par la commande inclut aussi l’attente dans la file et le traitement en aval.

Comparer la date du dernier paiement des 36 premières commandes entre S3-hold et S3 donne un premier contraste descriptif. Le test ne valide ni le seuil de neuf messages, ni la supériorité de D₁. H3 exige une campagne indépendante et des comparaisons appariées avec C et Cₑ. Les six témoins d’un essai partagent une file et une base. Ils ne constituent pas six réplications indépendantes.

### Recalculer le contraste

Après le lancement local, exécuter la commande suivante. Pour une exécution GitHub, utiliser les chemins des trois fichiers extraits d’un même lancement. Vérifier la concordance du SDK, des images et du différentiel avant comparaison.

```bash
python3 research/eshop-bench/distributed/compare.py "$work"/{S3,S3-hold,S4}/evidence.json
```

`hold_minus_scale_ms` est la différence en millisecondes entre les dates relatives du dernier paiement du lot initial, sans puis avec renfort. Le script recalcule chaque verdict à partir des 42 commandes. Il refuse les scénarios manquants, les doublons, les écarts de qualification et les verdicts incohérents.
