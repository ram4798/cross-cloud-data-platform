"""Orchestrate the local cross-cloud ingestion platform."""

import json
import os
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from airflow.sdk import dag, task


def project_root():
    return Path(
        os.getenv(
            "CROSS_CLOUD_PROJECT_ROOT",
            str(Path(__file__).resolve().parents[2]),
        )
    ).resolve()


def pipeline_python():
    return Path(
        os.getenv(
            "CROSS_CLOUD_PIPELINE_PYTHON",
            str(project_root() / ".venv" / "bin" / "python"),
        )
    ).absolute()


def work_directory():
    return project_root() / "data" / "airflow" / "ingestion"


def warehouse_database():
    return project_root() / "data" / "airflow" / "warehouse.duckdb"


def run_command(command, capture=False):
    root = project_root()

    env = os.environ.copy()

    env["PATH"] = str(pipeline_python().parent) + os.pathsep + env.get("PATH", "")

    env["WAREHOUSE_PATH"] = str(warehouse_database())

    result = subprocess.run(
        command,
        cwd=root,
        env=env,
        text=True,
        capture_output=capture,
        check=False,
    )

    if capture:
        if result.stderr:
            print(result.stderr)

        if result.stdout:
            print(result.stdout)

    result.check_returncode()
    return result.stdout


def run_script(script, *args, capture=False):
    python = pipeline_python()

    return run_command(
        [str(python), f"scripts/{script}", *args],
        capture=capture,
    )


@dag(
    dag_id="cross_cloud_local",
    description="Local AWS-to-GCP ingestion and analytics pipeline",
    schedule="0 2 * * *",
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True,
    default_args={
        "owner": "data-engineering",
        "retries": 2,
        "retry_delay": timedelta(minutes=1),
        "execution_timeout": timedelta(minutes=15),
    },
    tags=["cross-cloud", "ingestion", "dbt", "local"],
)
def cross_cloud_pipeline():

    @task
    def validate_sources():
        run_script("check_infrastructure.py")
        run_script("validate_sources.py")

    @task
    def extract_sources():
        run_script(
            "run_ingestion.py",
            "--source",
            "all",
            "--work-dir",
            str(work_directory()),
        )

    @task
    def upload_gcs():
        output = run_script(
            "upload_gcs.py",
            "--input",
            str(work_directory() / "raw"),
            capture=True,
        )

        result = json.loads(output)

        print("Verified manifest:", result["manifest"])
        print("Transferred records:", result["records"])

        return result["manifest"]

    @task(task_id="load_bronze")
    def load_bronze_task(manifest):
        database = warehouse_database()

        database.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        run_script(
            "load_bronze.py",
            "--manifest",
            manifest,
            "--database",
            str(database),
        )

    @task
    def build_reference_warehouse():
        run_script(
            "transform_warehouse.py",
            "--database",
            str(warehouse_database()),
        )

    @task
    def build_dbt():
        root = project_root()
        profile = root / "dbt" / "profiles.yml"

        if not profile.exists():
            shutil.copyfile(
                root / "dbt" / "profiles.example.yml",
                profile,
            )

        run_command(
            [
                str(pipeline_python().parent / "dbt"),
                "build",
                "--project-dir",
                "dbt",
                "--profiles-dir",
                "dbt",
                "--target",
                "local",
            ]
        )

    @task
    def quality_gate():
        database = str(warehouse_database())

        run_script(
            "check_warehouse.py",
            "--database",
            database,
        )

        run_script(
            "check_dbt.py",
            "--database",
            database,
        )

    validation = validate_sources()
    extraction = extract_sources()
    manifest = upload_gcs()
    bronze = load_bronze_task(manifest)
    reference = build_reference_warehouse()
    transformations = build_dbt()
    quality = quality_gate()

    validation >> extraction >> manifest
    bronze >> reference >> transformations >> quality


pipeline = cross_cloud_pipeline()
