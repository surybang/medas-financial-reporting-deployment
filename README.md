# medas-financial-reporting-deployment

Manifests GitOps de l'application [MEDAS Financial Reporting](https://github.com/surybang/MEDAS-Financial-Reporting), déployée sur SSP Cloud avec ArgoCD.

| Fichier | Rôle |
| --- | --- |
| `application.yaml` | `Application` ArgoCD qui suit le dossier `deployment/` de ce dépôt |
| `deployment/deployment.yaml` | App Streamlit |
| `deployment/service.yaml`, `deployment/ingress.yaml` | Exposition de l'app en HTTPS |
| `deployment/job-reporting.yaml` | Job qui génère le reporting après chaque synchronisation |
| `s3/policy.json` | Droits du compte de service S3 : lecture et écriture limitées au préfixe `MEDAS-FinancialReporting/` |
| `s3/create_service_account.py` | Création du compte de service et vérification de ses droits |

Les données vivent sur le stockage S3 de SSP Cloud, dans `fabienhos/MEDAS-FinancialReporting/`. Le namespace ne contient aucun état : il peut être supprimé et reconstruit à tout moment.

## Déployer depuis un namespace vide

### 1. Créer le compte de service S3

Depuis un service VS Code récent (ses identifiants temporaires doivent être valides), à la racine de ce dépôt :

```bash
export S3_BUCKET=<username>
export MEDAS_REPORTING_SA_SECRET_KEY=$(gpg --gen-random --armor 1 16)
uv run --no-project --with minio python s3/create_service_account.py
```

Le script crée le compte de service `sa-medas-<username>` (le nom d'un compte de service est unique sur toute la plateforme) avec les droits de `s3/policy.json`, puis se reconnecte avec ce compte pour lister `<username>/MEDAS-FinancialReporting/`.

La clé secrète n'est affichée nulle part et ne peut pas être relue : rangez-la immédiatement dans **Mes secrets** (Vault) sur Onyxia, dans un secret `medas-reporting` contenant :

- `MEDAS_REPORTING_SA_ACCESS_KEY=sa-medas-<username>`
- `MEDAS_REPORTING_SA_SECRET_KEY=<valeur de $SA_SECRET_KEY>`

En sélectionnant ce secret dans l'onglet Vault au lancement d'un VS Code, les deux variables sont disponibles dans le terminal.

### 2. Créer le secret Kubernetes

C'est la seule ressource qui n'est pas dans Git :

```bash
kubectl create secret generic s3-credentials \
  --from-literal=access-key="$MEDAS_REPORTING_SA_ACCESS_KEY" \
  --from-literal=secret-key="$MEDAS_REPORTING_SA_SECRET_KEY"
```

### 3. Lancer ArgoCD et l'application

1. Lancer le service ArgoCD depuis le catalogue Onyxia.
2. Appliquer l'`Application` : `kubectl apply -f application.yaml`. Ne pas passer par le formulaire **New App** : rempli champ par champ, il crée l'application en synchronisation manuelle.

ArgoCD crée le Deployment, le Service et l'Ingress, puis lance le Job de reporting une fois l'app prête.

## Livrer une nouvelle version

1. Publier une release dans le dépôt applicatif (`git tag vX.Y.Z && git push --tags`) : la CI publie l'image `X.Y.Z`, sans le `v`.
2. Remplacer le tag de l'image dans `deployment/deployment.yaml` **et** dans `deployment/job-reporting.yaml`.
3. Merger sur `main` : ArgoCD synchronise, puis relance le Job. Grâce aux annotations `PostSync` et `BeforeHookCreation`, l'ancien Job est supprimé et recréé avec la nouvelle image.
