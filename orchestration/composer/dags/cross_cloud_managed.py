"""Cloud Composer orchestration for the AWS-to-GCP pipeline."""

import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

try:
    from airflow.sdk import DAG
except ImportError:
    from airflow import DAG

try:
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:
    from airflow.operators.python import PythonOperator


def run_cloud_snapshot():
    """Execute a full cloud snapshot using an isolated runtime directory."""
    archive_path = Path(__file__).resolve().parent / "cross_cloud_runtime.zip"

    if not archive_path.is_file():
        raise FileNotFoundError("Composer runtime archive has not been deployed.")

    if os.environ.get("APP_ENV") != "cloud":
        raise ValueError("Managed DAG requires APP_ENV=cloud")

    with TemporaryDirectory(prefix="cross-cloud-") as directory:
        root = Path(directory)

        with ZipFile(archive_path) as archive:
            for member in archive.namelist():
                path = Path(member)

                if path.is_absolute() or ".." in path.parts:
                    raise ValueError("Unsafe runtime archive path")

            archive.extractall(root)

        env = os.environ.copy()

        env["PYTHONPATH"] = os.pathsep.join(
            filter(
                None,
                [
                    str(root / "src"),
                    env.get("PYTHONPATH", ""),
                ],
            )
        )

        bundled_ca = root / "certs" / "rds-ca.pem"

        if bundled_ca.is_file():
            env["POSTGRES_SSLROOTCERT"] = str(bundled_ca)

        subprocess.run(
            [
                sys.executable,
                str(root / "scripts" / "run_federated_pipeline.py"),
                "--execute",
                "--work-dir",
                str(root / "work"),
            ],
            cwd=root,
            env=env,
            check=True,
        )


with DAG(
    dag_id="cross_cloud_managed",
    description="Federated AWS-to-GCP ingestion and BigQuery transformations",
    start_date=datetime(2026, 1, 1, tzinfo=UTC),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True,
    default_args={
        "owner": "data-platform",
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["aws", "gcp", "bigquery", "composer"],
) as dag:
    execute_cloud_pipeline = PythonOperator(
        task_id="execute_federated_pipeline",
        python_callable=run_cloud_snapshot,
        execution_timeout=timedelta(minutes=45),
    )
