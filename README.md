# medas-financial-reporting-deployment

Manifests GitOps de l'application [MEDAS Financial Reporting](https://github.com/surybang/MEDAS-Financial-Reporting), déployée sur SSP Cloud avec ArgoCD.

| Fichier | Rôle |
| --- | --- |
| `application.yaml` | `Application` ArgoCD qui suit le dossier `deployment/` de ce dépôt |
| `deployment/deployment.yaml` | App Streamlit |
| `deployment/service.yaml`, `deployment/ingress.yaml` | Exposition de l'app en HTTPS |
| `deployment/job-reporting.yaml` | Job qui génère le reporting après chaque synchronisation |
| `s3/policy.json` | Droits du compte de service S3 : lecture et écriture limitées au préfixe `MEDAS-FinancialReporting/` |

Les données vivent sur le stockage S3 de SSP Cloud, dans `fabienhos/MEDAS-FinancialReporting/`. Le namespace ne contient aucun état : il peut être supprimé et reconstruit à tout moment.

## Déployer depuis un namespace vide

### 1. Créer le compte de service S3 (une seule fois)

Depuis un service VS Code récent (ses identifiants temporaires doivent être valides), à la racine de ce dépôt :

```bash
SECRET_KEY=$(gpg --gen-random --armor 1 16)
mc admin accesskey create s3 $AWS_ACCESS_KEY_ID \
  --access-key="sa-medas-reporting" \
  --secret-key="$SECRET_KEY" \
  --policy="s3/policy.json"
echo "$SECRET_KEY"   # à ranger immédiatement dans un gestionnaire de mots de passe
```

La clé secrète n'est affichée qu'une seule fois. Pour vérifier le compte de service :

```bash
mc alias set medas https://minio.lab.sspcloud.fr sa-medas-reporting "$SECRET_KEY"
mc ls medas/fabienhos/MEDAS-FinancialReporting/
```

### 2. Créer le secret Kubernetes

C'est la seule ressource qui n'est pas dans Git :

```bash
kubectl create secret generic s3-credentials \
  --from-literal=access-key=sa-medas-reporting \
  --from-literal=secret-key="$SECRET_KEY"
```

### 3. Lancer ArgoCD et l'application

1. Lancer le service ArgoCD depuis le catalogue Onyxia.
2. Appliquer l'`Application` : `kubectl apply -f application.yaml`.

ArgoCD crée le Deployment, le Service et l'Ingress, puis lance le Job de reporting une fois l'app prête.

## Livrer une nouvelle version

1. Publier une release dans le dépôt applicatif (`git tag vX.Y.Z && git push --tags`) : la CI publie l'image `X.Y.Z`, sans le `v`.
2. Remplacer le tag de l'image dans `deployment/deployment.yaml` **et** dans `deployment/job-reporting.yaml`.
3. Merger sur `main` : ArgoCD synchronise, puis relance le Job.
