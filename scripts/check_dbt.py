"""Validate dbt models against the reference warehouse."""

import argparse
from pathlib import Path

import duckdb

SILVER_MODELS = [
    "customers",
    "products",
    "orders",
    "order_items",
    "payments",
    "events",
]

GOLD_MODELS = [
    "dim_customers",
    "dim_products",
    "fact_orders",
    "fact_sales",
    "daily_revenue",
    "product_performance",
    "customer_summary",
    "conversion_funnel",
]


def validate_dbt(database):
    if not Path(database).is_file():
        raise FileNotFoundError(database)

    pairs = [(f"silver.{name}", f"dbt_staging.stg_{name}") for name in SILVER_MODELS]

    pairs.extend((f"gold.{name}", f"dbt_marts.{name}") for name in GOLD_MODELS)

    with duckdb.connect(
        str(database),
        read_only=True,
    ) as con:
        con.execute("SET TimeZone = 'America/New_York'")

        for reference, model in pairs:
            missing = con.execute(
                f"""
                SELECT COUNT(*) FROM (
                    SELECT * FROM {reference}
                    EXCEPT ALL
                    SELECT * FROM {model}
                ) AS differences
                """
            ).fetchone()[0]

            extra = con.execute(
                f"""
                SELECT COUNT(*) FROM (
                    SELECT * FROM {model}
                    EXCEPT ALL
                    SELECT * FROM {reference}
                ) AS differences
                """
            ).fetchone()[0]

            if missing or extra:
                raise AssertionError(f"{model}: missing={missing}, extra={extra}")

            count = con.execute(f"SELECT COUNT(*) FROM {model}").fetchone()[0]

            print(f"[PASS] {model}: {count} matching records")

    print("[PASS] All 14 warehouse models reconciled")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--database",
        default="data/warehouse/ecommerce.duckdb",
    )

    args = parser.parse_args()
    validate_dbt(args.database)


if __name__ == "__main__":
    main()
