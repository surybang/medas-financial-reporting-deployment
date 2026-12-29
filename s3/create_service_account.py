"""Crée le compte de service S3 de l'application et vérifie ses droits.

Usage, depuis un service VS Code SSP Cloud (droit d'admin)

    export S3_BUCKET=<username>
    export SA_MEDAS_SA_SECRET_KEY=$(gpg --gen-random --armor 1 16)
    uv run --no-project --with minio python s3/create_service_account.py
"""

import os
from pathlib import Path

from minio import Minio, MinioAdmin
from minio.credentials import StaticProvider

BUCKET = os.environ["S3_BUCKET"]
SECRET_KEY = os.environ["MEDAS_REPORTING_SA_SECRET_KEY"]
# Le nom d'un compte de service est unique sur toute la plateforme
ACCESS_KEY = os.environ.get("MEDAS_REPORTING_SA_ACCESS_KEY", f"sa-medas-{BUCKET}")
PREFIX = "MEDAS-FinancialReporting/"
POLICY = Path(__file__).parent / "policy.json"

if f"arn:aws:s3:::{BUCKET}" not in POLICY.read_text():
    raise SystemExit(f"policy.json ne mentionne pas le bucket {BUCKET} : corrigez-le")

endpoint = os.environ["AWS_S3_ENDPOINT"].removeprefix("https://")

# 1. Création, avec les identifiants temporaires de l'utilisateur
admin = MinioAdmin(
    endpoint=endpoint,
    credentials=StaticProvider(
        os.environ["AWS_ACCESS_KEY_ID"],
        os.environ["AWS_SECRET_ACCESS_KEY"],
        os.environ.get("AWS_SESSION_TOKEN"),
    ),
)
admin.add_service_account(
    access_key=ACCESS_KEY,
    secret_key=SECRET_KEY,
    policy_file=POLICY,
)
print(f"Compte de service {ACCESS_KEY} créé")

# 2. Vérification, avec le compte de service lui-même
client = Minio(endpoint, access_key=ACCESS_KEY, secret_key=SECRET_KEY)
objects = [o.object_name for o in client.list_objects(BUCKET, prefix=PREFIX)]
print(f"Accès vérifié : {len(objects)} élément(s) sous {BUCKET}/{PREFIX}")
for name in objects:
    print(f"  {name}")
