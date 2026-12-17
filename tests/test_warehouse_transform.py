"""Tests for warehouse transformation behavior."""

import duckdb
import pytest

from cross_cloud.generators.ecommerce import EcommerceGenerator
from cross_cloud.generators.events import EventGenerator
from cross_cloud.storage.parquet import write_parquet
from cross_cloud.warehouse.transform import transform_warehouse


@pytest.fixture
def warehouse(tmp_path):
    database = tmp_path / "warehouse.duckdb"

    records = EcommerceGenerator(seed=42).generate_all(
        customer_count=20,
        product_count=10,
        order_count=100,
    )

    records["events"] = EventGenerator(seed=42).generate_events(
        customer_ids=list(range(1, 21)),
        product_ids=list(range(1, 11)),
        count=500,
    )

    with duckdb.connect(str(database)) as db:
        db.execute("CREATE SCHEMA bronze")

        for table, rows in records.items():
            path = write_parquet(
                rows,
                tmp_path / f"{table}.parquet",
            )

            db.execute(
                f"""
                CREATE TABLE bronze.{table} AS
                SELECT *,
                    'test.parquet' AS _source_object
                FROM read_parquet(?)
                """,
                [str(path)],
            )

            if table != "events":
                db.execute(f"""
                    ALTER TABLE bronze.{table}
                    ADD COLUMN created_at TIMESTAMPTZ
                    DEFAULT CURRENT_TIMESTAMP
                """)

                db.execute(f"""
                    ALTER TABLE bronze.{table}
                    ADD COLUMN updated_at TIMESTAMPTZ
                    DEFAULT CURRENT_TIMESTAMP
                """)

    return database


def test_transform_counts(warehouse):
    result = transform_warehouse(warehouse)

    assert result["silver.customers"] == 20
    assert result["silver.products"] == 10
    assert result["silver.orders"] == 100
    assert result["silver.order_items"] == 300
    assert result["gold.fact_sales"] == 300
    assert result["silver.events"] == 500
    assert len(result) == 14


def test_latest_order_selected(warehouse):
    with duckdb.connect(str(warehouse)) as db:
        db.execute("""
            INSERT INTO bronze.orders
            SELECT * REPLACE (
                'delivered' AS order_status,
                updated_at + INTERVAL '1 hour'
                    AS updated_at
            )
            FROM bronze.orders
            WHERE order_id = 1
        """)

    transform_warehouse(warehouse)

    with duckdb.connect(str(warehouse)) as db:
        result = db.execute("""
            SELECT order_status
            FROM silver.orders
            WHERE order_id = 1
        """).fetchall()

    assert result == [("delivered",)]


def test_revenue_reconciliation(warehouse):
    transform_warehouse(warehouse)

    with duckdb.connect(str(warehouse)) as db:
        orders = db.execute("""
            SELECT SUM(revenue)
            FROM gold.fact_orders
        """).fetchone()[0]

        sales = db.execute("""
            SELECT SUM(revenue)
            FROM gold.fact_sales
        """).fetchone()[0]

    assert orders == sales


def test_cancelled_orders_excluded(warehouse):
    with duckdb.connect(str(warehouse)) as db:
        db.execute("""
            UPDATE bronze.orders
            SET order_status = 'cancelled'
            WHERE order_id = 1
        """)

        db.execute("""
            UPDATE bronze.payments
            SET payment_status = 'completed'
            WHERE order_id = 1
        """)

    transform_warehouse(warehouse)

    with duckdb.connect(str(warehouse)) as db:
        revenue = db.execute("""
            SELECT revenue
            FROM gold.fact_orders
            WHERE order_id = 1
        """).fetchone()[0]

    assert revenue == 0


def test_repeatable_transformations(warehouse):
    first = transform_warehouse(warehouse)
    second = transform_warehouse(warehouse)

    assert first == second


def test_missing_database(tmp_path):
    with pytest.raises(FileNotFoundError):
        transform_warehouse(tmp_path / "missing.duckdb")
