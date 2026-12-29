"""Crée le compte de service S3 de l'application et vérifie ses droits.

on passe par le package Python `minio`, qui appelle l'API d'administration.

Usage, depuis un service VS Code SSP Cloud :

    export SA_SECRET_KEY=$(gpg --gen-random --armor 1 16)
    uv run --no-project --with minio python s3/create_service_account.py
"""

import os
from pathlib import Path

from minio import Minio, MinioAdmin
from minio.credentials import StaticProvider

ACCESS_KEY = os.environ.get("SA_ACCESS_KEY", "sa-medas-reporting")
SECRET_KEY = os.environ["SA_SECRET_KEY"]
BUCKET = os.environ.get("S3_BUCKET", "fabienhos")
PREFIX = "MEDAS-FinancialReporting/"
POLICY = Path(__file__).parent / "policy.json"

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
