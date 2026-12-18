"""End-to-end warehouse integration test."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from check_dbt import validate_dbt
from check_warehouse import validate_warehouse
from upload_gcs import transfer_files

from cross_cloud.settings import load_settings
from cross_cloud.storage.gcs import GCSStorage
from cross_cloud.warehouse.bronze import load_bronze
from cross_cloud.warehouse.transform import transform_warehouse


def main():
    destination = GCSStorage(
        load_settings(),
        bucket_name=f"warehouse-test-{uuid4().hex[:12]}",
    )

    destination.ensure_bucket()

    try:
        with TemporaryDirectory() as directory:
            root = Path(directory)

            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_ingestion.py",
                    "--work-dir",
                    str(root),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            upload = transfer_files(
                root / "raw",
                destination,
            )

            assert upload["records"] == 46200

            database = root / "warehouse.duckdb"

            bronze = load_bronze(
                destination,
                upload["manifest"],
                database,
            )

            assert bronze["records"] == 46200

            first = transform_warehouse(database)
            second = transform_warehouse(database)

            assert first == second
            assert len(first) == 14
            assert first["gold.fact_sales"] == 15000
            assert first["silver.events"] == 20000

            validate_warehouse(str(database))

            subprocess.run(
                [
                    "make",
                    "dbt-build",
                    f"WAREHOUSE_PATH={database}",
                ],
                check=True,
            )

            validate_dbt(database)

            print("[PASS] dbt transformations and reconciliation")

            print("[PASS] End-to-end Bronze load")
            print("[PASS] Silver and Gold transformations")
            print("[PASS] Repeatable warehouse execution")
            print("[PASS] Warehouse integration complete")

    finally:
        destination.bucket.delete(force=True)


if __name__ == "__main__":
    main()
