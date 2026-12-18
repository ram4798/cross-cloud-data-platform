"""Explicitly enabled AWS-to-GCP cloud pipeline."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from run_ingestion import ingest_postgres, ingest_s3
from upload_gcs import transfer_files

from cross_cloud.logging_utils import configure_logging
from cross_cloud.settings import load_cloud_settings
from cross_cloud.state.store import StateStore
from cross_cloud.storage.gcs import GCSStorage
from cross_cloud.warehouse.bigquery_loader import load_bigquery

ROOT = Path(__file__).resolve().parents[1]


def run_dbt(settings):
    """Execute dbt transformations against BigQuery."""

    env = os.environ.copy()

    env["BIGQUERY_PROJECT_ID"] = settings.bigquery_project_id
    env["BIGQUERY_LOCATION"] = settings.bigquery_location
    env["BIGQUERY_RAW_DATASET"] = settings.bigquery_raw_dataset
    env["WAREHOUSE_PATH"] = ":memory:"

    dbt = Path(sys.executable).parent / "dbt"

    with TemporaryDirectory() as directory:
        shutil.copyfile(
            ROOT / "dbt" / "profiles.example.yml",
            Path(directory) / "profiles.yml",
        )

        subprocess.run(
            [
                str(dbt),
                "build",
                "--project-dir",
                str(ROOT / "dbt"),
                "--profiles-dir",
                directory,
                "--target",
                "bigquery",
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )


def validate_work_directory(work_directory):
    directory = Path(work_directory).resolve()

    reserved = [
        ROOT / "data" / "ingestion",
        ROOT / "data" / "airflow",
        ROOT / "data" / "warehouse",
    ]

    for path in reserved:
        if (
            directory == path
            or directory.is_relative_to(path)
            or path.is_relative_to(directory)
        ):
            raise ValueError("Cloud work directory must be separate from local data.")

    return directory


def execute_pipeline(settings, work_directory):
    configure_logging(settings.log_level)

    work_directory = validate_work_directory(work_directory)

    destination = GCSStorage(settings)
    destination.ensure_bucket()

    root = work_directory / "raw"

    store = StateStore(work_directory / "state" / "ingestion.db")

    postgres_records = ingest_postgres(settings, store, root)

    s3_records = ingest_s3(settings, store, root)

    upload = transfer_files(root, destination)

    warehouse = load_bigquery(
        destination,
        upload["manifest"],
        settings,
    )

    run_dbt(settings)

    return {
        "mode": "cloud",
        "new_records": postgres_records + s3_records,
        "upload": upload,
        "warehouse": warehouse,
        "status": "success",
    }


def main(argv=None):
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Explicitly enable real cloud API calls",
    )

    parser.add_argument("--work-dir")

    args = parser.parse_args(argv)

    if not args.execute:
        print("[DRY RUN] No cloud API calls will be made.")
        print("AWS PostgreSQL and S3 extraction")
        print("Verified Parquet upload to GCS")
        print("Manifest-driven BigQuery loading")
        print("BigQuery dbt transformation and tests")
        return

    if not args.work_dir:
        parser.error("--execute requires --work-dir")

    settings = load_cloud_settings()

    result = execute_pipeline(
        settings,
        args.work_dir,
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
