# M01 — Déployer Contoso Commerce

**Planete IT · AARM Microsoft Accelerator · v0.1**

Objectif : disposer d’une application distribuée eShop opérationnelle et d’un parcours métier reproductible avant M02. Contoso Commerce est le nom du laboratoire ; aucune modification du métier eShop, aucune activation d’agent, aucun accès Azure nécessaire pour la première étape.

## Référence figée

- Amont : [dotnet/eShop](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd), MIT. La révision se trouve dans `upstream.sha`.
- SDK minimal de la révision : .NET 11.0.100 ; le `global.json` autorise les feature bands ultérieures de .NET 11.
- Aspire SDK 17.0.0 (voir `aspire.config.json`) ; CLI compatible.
- Docker/OCI, Git, Node.js LTS et Chromium pour les parcours Playwright.
- Le modèle contient déjà un environnement Azure Container Apps. Il **ne nécessite pas azure.yaml ni azd** pour ce chemin de déploiement.
- Foundry reste désactivé ; jamais de données, comptes ni secrets de production.
- Le SHA fige le code, pas tous les artefacts : images et packages transitifs peuvent évoluer (ex. pgvector avec tag latest). Consigner les versions réellement utilisées.

## 1. Démarrer en local

Depuis la racine AARM (Bash, Linux/macOS, ou WSL2 avec Docker compatible) :

```bash
git --version
docker info
bash modules/M01-application/bootstrap.sh
cd .work/eshop
git rev-parse HEAD
dotnet --version
aspire --version
export UseFoundry=false
aspire run
```

Ouvrir en local l’URL du dashboard indiquée par Aspire, puis l’URL Online Store. Ne jamais copier le jeton du dashboard dans un ticket/communiqué. Vérifier les ressources et les erreurs de démarrage. Arrêter par Ctrl+C. Le portail HTTP utilisé par les tests est réservé à la machine de test.

## 2. Valider automatiquement

Dans un checkout dédié, sans autre AppHost en cours et avec Docker démarré :

```bash
dotnet build eShop.Web.slnf
dotnet test --solution eShop.Web.slnf --no-build --no-progress --output detailed
npm ci
npx playwright install --with-deps chromium  # Linux CI ; sur poste, adapter les dépendances
export ESHOP_USE_HTTP_ENDPOINTS=1 UseFoundry=false
# USERNAME1 et PASSWORD : compte de démonstration préchargé documenté
# dans .github/workflows/playwright.yml à la révision amont ; jamais un vrai compte.
npm run test:e2e
```

Le workflow AARM M01 local exécute ces validations sur un runner éphémère. Le test Playwright checkout établit qu’une commande de démonstration apparaît dans l’historique ; il ne valide pas un paiement réel. L’artefact public est limité à la synthèse numérique (pas de trace, session, capture, données de formulaire ou jeton). Pour capturer l’écran pédagogique, préférer un poste de test personnel et masquer les secrets.

## 3. Déployer dans Azure

Consulter [azure-runbook.fr.md](azure-runbook.fr.md). Région choisie : West Europe. Plafond autorisé : 20 € pour une session courte, avec estimation préalable et nettoyage. **Aucune ressource n’est créée par la CI.** Les tests locaux, previews et tarifs publics ne nécessitent aucune identité Azure ; le préflight OIDC manuel, protégé, est limité au rôle Reader du groupe M01. Voir le [candidat de déploiement](azure-lab/deployment-candidate.fr.md). Aucun déploiement avant validation du test local, de l’identité, du plan de ressources et de l’estimation.

## 4. Validation

[Critères et preuves](acceptance.md) · [Architecture](architecture.mmd) · [Journal](journal.md).

Statut : baseline locale et préflight Reader vérifiés ; déploiement cloud en attente de G3. Voir la [revue cloud](cloud-gate.fr.md).
