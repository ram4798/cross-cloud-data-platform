"""Verify local infrastructure connectivity."""

import os

import boto3
import psycopg
from dotenv import load_dotenv
from google.auth.credentials import AnonymousCredentials
from google.cloud import storage

load_dotenv()


def check_postgres():
    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    ) as conn:
        result = conn.execute("SELECT 1").fetchone()
        assert result == (1,)

    print("[PASS] PostgreSQL connectivity")


def check_s3():
    client = boto3.client(
        "s3",
        endpoint_url=os.environ["AWS_ENDPOINT_URL"],
        aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
        region_name=os.environ["AWS_DEFAULT_REGION"],
    )

    client.list_buckets()
    print("[PASS] Amazon S3 emulator connectivity")


def check_gcs():
    client = storage.Client(
        project=os.environ["GCP_PROJECT_ID"],
        credentials=AnonymousCredentials(),
        client_options={
            "api_endpoint": os.environ["STORAGE_EMULATOR_HOST"]
        },
    )

    list(client.list_buckets())
    print("[PASS] Google Cloud Storage emulator connectivity")


def main():
    if os.environ.get("APP_ENV") != "local":
        raise RuntimeError("This script is for local development only.")

    check_postgres()
    check_s3()
    check_gcs()
    print("All infrastructure checks passed.")


if __name__ == "__main__":
    main()
