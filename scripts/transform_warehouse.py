"""Build Silver and Gold analytical tables."""

import argparse
import json

from cross_cloud.warehouse.transform import transform_warehouse


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--database",
        default="data/warehouse/ecommerce.duckdb",
    )

    args = parser.parse_args()

    result = transform_warehouse(args.database)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
