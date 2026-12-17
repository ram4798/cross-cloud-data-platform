"""End-to-end cross-cloud ingestion verification."""

import io
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pyarrow.parquet as pq

from cross_cloud.settings import load_settings
from cross_cloud.storage.gcs import (
    GCSStorage,
    sha256_bytes,
)


def execute(command):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
    )

    if result.returncode:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        result.check_returncode()

    return result.stdout


def main():
    settings = load_settings()

    bucket_name = f"cross-cloud-test-{uuid4().hex[:12]}"

    destination = GCSStorage(
        settings,
        bucket_name=bucket_name,
    )

    try:
        destination.ensure_bucket()

        with TemporaryDirectory() as directory:
            execute(
                [
                    sys.executable,
                    "scripts/run_ingestion.py",
                    "--work-dir",
                    directory,
                ]
            )

            root = Path(directory) / "raw"

            command = [
                sys.executable,
                "scripts/upload_gcs.py",
                "--input",
                str(root),
                "--bucket",
                bucket_name,
            ]

            first = json.loads(execute(command))
            second = json.loads(execute(command))

            assert first["uploaded"] == 57
            assert first["records"] == 46200

            assert second["uploaded"] == 0
            assert second["skipped"] == 57

            assert first["manifest"] == second["manifest"]

            manifest_blob = destination.bucket.blob(first["manifest"])

            manifest = json.loads(manifest_blob.download_as_bytes())

            records = 0

            for entry in manifest["files"]:
                blob = destination.bucket.blob(entry["object_name"])

                content = blob.download_as_bytes()

                assert sha256_bytes(content) == entry["sha256"]

                row_count = pq.read_metadata(io.BytesIO(content)).num_rows

                assert row_count == entry["records"]

                records += row_count

            objects = destination.list_objects(prefix="raw/")

            assert len(objects) == 57

            assert records == 46200

            manifests = destination.list_objects(prefix="manifests/")

            assert len(manifests) == 1

            print("[PASS] Initial GCS uploads: 57")
            print("[PASS] Repeated GCS uploads: 0")
            print("[PASS] Duplicate files skipped: 57")
            print("[PASS] Destination records: 46200")
            print("[PASS] SHA-256 checksum validation")
            print("[PASS] Manifest reconciliation")
            print("[PASS] Deterministic manifest: 1")

    finally:
        # Delete only the unique integration-test bucket.
        destination.bucket.delete(force=True)


if __name__ == "__main__":
    main()
