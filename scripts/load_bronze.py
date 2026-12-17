"""Load a verified GCS manifest into the local warehouse."""

import argparse
import json

from cross_cloud.settings import load_settings
from cross_cloud.storage.gcs import GCSStorage
from cross_cloud.warehouse.bronze import load_bronze


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--manifest",
        required=True,
    )

    parser.add_argument(
        "--database",
        default="data/warehouse/ecommerce.duckdb",
    )

    args = parser.parse_args()

    destination = GCSStorage(load_settings())

    result = load_bronze(
        destination,
        args.manifest,
        args.database,
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
