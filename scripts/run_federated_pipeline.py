"""Run the cloud pipeline using temporary workload credentials."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

import boto3
from botocore import UNSIGNED
from botocore.config import Config
from google.auth.transport.requests import Request
from google.cloud import secretmanager
from google.oauth2 import id_token

REQUIRED_SETTINGS = (
    "AWS_ROLE_ARN",
    "AWS_DEFAULT_REGION",
    "AWS_WEB_IDENTITY_AUDIENCE",
    "GCP_PROJECT_ID",
    "POSTGRES_PASSWORD_SECRET_ID",
)


def build_environment(environ):
    """Build an isolated runtime environment without writing secrets to disk."""
    if environ.get("APP_ENV") != "cloud":
        raise ValueError("Federated execution requires APP_ENV=cloud")

    missing = [name for name in REQUIRED_SETTINGS if not environ.get(name)]

    if missing:
        raise ValueError("Missing runtime settings: " + ", ".join(missing))

    token = id_token.fetch_id_token(
        Request(),
        environ["AWS_WEB_IDENTITY_AUDIENCE"],
    )

    sts = boto3.client(
        "sts",
        region_name=environ["AWS_DEFAULT_REGION"],
        config=Config(
            signature_version=UNSIGNED,
            ignore_configured_endpoint_urls=True,
        ),
    )

    result = sts.assume_role_with_web_identity(
        RoleArn=environ["AWS_ROLE_ARN"],
        RoleSessionName="cross-cloud-ingestion",
        WebIdentityToken=token,
        DurationSeconds=3600,
    )

    credentials = result["Credentials"]

    secret_name = (
        f"projects/{environ['GCP_PROJECT_ID']}/"
        f"secrets/{environ['POSTGRES_PASSWORD_SECRET_ID']}/"
        "versions/latest"
    )

    secret_client = secretmanager.SecretManagerServiceClient()

    secret = secret_client.access_secret_version(request={"name": secret_name})

    password = secret.payload.data.decode("utf-8")

    if not password:
        raise ValueError("Database password secret is empty")

    runtime = dict(environ)

    for name in (
        "AWS_PROFILE",
        "AWS_DEFAULT_PROFILE",
        "AWS_WEB_IDENTITY_TOKEN_FILE",
        "AWS_SECURITY_TOKEN",
    ):
        runtime.pop(name, None)

    runtime.update(
        {
            "AWS_ACCESS_KEY_ID": credentials["AccessKeyId"],
            "AWS_SECRET_ACCESS_KEY": credentials["SecretAccessKey"],
            "AWS_SESSION_TOKEN": credentials["SessionToken"],
            "POSTGRES_PASSWORD": password,
        }
    )

    return runtime


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Execute the cloud pipeline with federated credentials"
    )

    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--work-dir", type=Path)

    args = parser.parse_args(argv)

    if not args.execute:
        print("[DRY RUN] Google identity token")
        print("[DRY RUN] AWS STS credential exchange")
        print("[DRY RUN] Secret Manager password retrieval")
        print("[DRY RUN] Execute cross-cloud ingestion pipeline")
        print("[DRY RUN] No cloud API calls will be made.")
        return 0

    if args.work_dir is None:
        parser.error("--execute requires --work-dir")

    runtime = build_environment(os.environ)

    runner = Path(__file__).resolve().with_name("run_cloud_pipeline.py")

    completed = subprocess.run(
        [
            sys.executable,
            str(runner),
            "--execute",
            "--work-dir",
            str(args.work_dir.resolve()),
        ],
        env=runtime,
        check=False,
    )

    return completed.returncode


if __name__ == "__main__":
    sys.exit(main())
