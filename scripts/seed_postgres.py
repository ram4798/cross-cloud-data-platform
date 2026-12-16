"""Populate the local PostgreSQL operational database."""

import os

import psycopg
from dotenv import load_dotenv
from psycopg import sql

from cross_cloud.generators.ecommerce import EcommerceGenerator

PRIMARY_KEYS = {
    "customers": "customer_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
}


def load_table(cursor, table, records):
    if not records:
        return

    columns = list(records[0])
    primary_key = PRIMARY_KEYS[table]

    query = sql.SQL(
        "INSERT INTO ecommerce.{} ({}) VALUES ({}) ON CONFLICT ({}) DO NOTHING"
    ).format(
        sql.Identifier(table),
        sql.SQL(", ").join(map(sql.Identifier, columns)),
        sql.SQL(", ").join(sql.Placeholder() for _ in columns),
        sql.Identifier(primary_key),
    )

    values = [tuple(record[column] for column in columns) for record in records]

    cursor.executemany(query, values)

    print(f"[PASS] {table}: {cursor.rowcount:,} new records inserted")

    cursor.execute(
        sql.SQL(
            "SELECT setval("
            "pg_get_serial_sequence(%s, %s), "
            "GREATEST(COALESCE(MAX({}), 1), 1), "
            "COUNT(*) > 0"
            ") FROM ecommerce.{}"
        ).format(
            sql.Identifier(primary_key),
            sql.Identifier(table),
        ),
        (f"ecommerce.{table}", primary_key),
    )


def main():
    load_dotenv()

    if os.environ.get("APP_ENV") != "local":
        raise RuntimeError("Synthetic seeding is permitted only locally.")

    if os.environ["POSTGRES_HOST"] not in {"localhost", "127.0.0.1"}:
        raise RuntimeError("A local database is required.")

    datasets = EcommerceGenerator(seed=42).generate_all()

    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    ) as connection:
        with connection.cursor() as cursor:
            for table, records in datasets.items():
                load_table(cursor, table, records)

    print("Database seeding completed successfully.")


if __name__ == "__main__":
    main()
