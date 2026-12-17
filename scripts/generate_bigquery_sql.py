"""Generate BigQuery SQL for future cloud deployment."""

import argparse
from pathlib import Path

from cross_cloud.settings import load_settings
from cross_cloud.storage.gcs import GCSStorage
from cross_cloud.warehouse.bigquery_sql import (
    generate_bronze_sql,
    generate_transform_sql,
)
from cross_cloud.warehouse.bronze import load_manifest


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--manifest", required=True)
    parser.add_argument(
        "--project",
        default="your-gcp-project",
    )
    parser.add_argument(
        "--bucket",
        default="your-gcp-bucket",
    )
    parser.add_argument(
        "--output",
        default="data/bigquery",
    )

    args = parser.parse_args()

    destination = GCSStorage(load_settings())

    manifest, _ = load_manifest(
        destination,
        args.manifest,
    )

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    bronze = generate_bronze_sql(
        manifest,
        args.project,
        args.bucket,
    )

    transforms = generate_transform_sql(args.project)

    (output / "001_bronze.sql").write_text(bronze)
    (output / "002_silver_gold.sql").write_text(transforms)

    print("BigQuery deployment SQL generated.")
    print("Output directory:", output)
    print("No cloud resources were created.")


if __name__ == "__main__":
    main()
