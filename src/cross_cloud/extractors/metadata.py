"""Metadata for supported PostgreSQL source tables."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TableConfig:
    schema: str
    name: str
    primary_key: str
    watermark_column: str = "updated_at"


SOURCE_TABLES = {
    "customers": TableConfig("ecommerce", "customers", "customer_id"),
    "products": TableConfig("ecommerce", "products", "product_id"),
    "orders": TableConfig("ecommerce", "orders", "order_id"),
    "order_items": TableConfig("ecommerce", "order_items", "order_item_id"),
    "payments": TableConfig("ecommerce", "payments", "payment_id"),
}


def get_table_config(table):
    if table not in SOURCE_TABLES:
        raise ValueError(f"Unsupported source table: {table}")

    return SOURCE_TABLES[table]
