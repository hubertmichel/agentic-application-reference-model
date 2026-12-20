# E01 · Rejeu des paiements avec les composants eShop

Depuis la racine AARM, utiliser un dossier de travail propre, Git et le SDK .NET 11.0.100. Le fichier JSON Lines est produit par le banc E01. Remplacer son chemin dans la dernière commande.

```bash
bash modules/M01-application/bootstrap.sh
test "$(git -C .work/eshop rev-parse HEAD)" = f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd
dotnet build research/eshop-bench/eshop/Replay.csproj --configuration Release
dotnet research/eshop-bench/eshop/bin/Release/net11.0/Replay.dll /tmp/orders.jsonl
```

La préparation télécharge [eShop](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd) et restaure les dépendances NuGet du domaine. Le projet référence `Ordering.Domain` et compile directement les fichiers du gestionnaire `PaymentProcessor` et ses contrats. Après compilation, le rejeu s’effectue en mémoire. Aucun accès Azure, hôte Aspire, courtier ou moyen de paiement réel n’est nécessaire.

Pour chacun des 16 lots, le programme vérifie les 42 identifiants, les heures de libération, le montant de 199,99 et le statut `StockConfirmed`. Une date de paiement déclenche le vrai gestionnaire. Un bus local recueille son unique réponse. Le banc relaie une réponse positive à l’agrégat, contrôle `Paid` et vérifie qu’un deuxième appel n’ajoute aucun effet métier. Le témoin négatif vérifie séparément le message de refus. Une date nulle laisse la commande en attente.

À 26 secondes, E01 exige trois paiements sur S3 et 36 sur S4. Les deux lots doivent rester ouverts. À 240 secondes, `eligible_by_time` indique si les délais simulés des six témoins et la fenêtre de 30 secondes sont compatibles avec une reprise. La valeur `False` est une issue possible. Les dates proviennent du simulateur. Ce test ne mesure ni latence réseau, ni persistance, ni visibilité client. Il ne valide pas à lui seul la reprise sur eShop déployé.

Pour le nettoyage local, supprimer uniquement les répertoires `bin` et `obj` créés ici et la copie de travail temporaire si elle était réservée à cet essai.
