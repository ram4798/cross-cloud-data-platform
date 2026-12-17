"""Generate BigQuery deployment SQL without cloud execution."""

import re
from collections import defaultdict

from cross_cloud.warehouse.bronze import SOURCE_GROUPS
from cross_cloud.warehouse.transform import SQL_FILES

TABLE_LAYOUTS = {
    "silver.orders": ("PARTITION BY order_day\nCLUSTER BY customer_id, order_status"),
    "silver.events": ("PARTITION BY event_date\nCLUSTER BY customer_id, event_type"),
    "gold.fact_orders": (
        "PARTITION BY order_day\nCLUSTER BY customer_id, order_status"
    ),
    "gold.fact_sales": ("PARTITION BY order_day\nCLUSTER BY product_id, customer_id"),
    "gold.daily_revenue": "PARTITION BY order_day",
}


def validate_identifier(value):
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,62}", value):
        raise ValueError(f"Invalid identifier: {value}")


def generate_bronze_sql(manifest, project, bucket):
    validate_identifier(project)
    validate_identifier(bucket)

    groups = defaultdict(list)

    for entry in manifest["files"]:
        name = entry["object_name"]
        prefix, filename = name.rsplit("/", 1)

        if prefix not in SOURCE_GROUPS:
            raise ValueError(f"Unknown source: {name}")

        if not re.fullmatch(r"[a-f0-9]{64}\.parquet", filename):
            raise ValueError(f"Invalid file name: {filename}")

        table = SOURCE_GROUPS[prefix]
        groups[table].append(f"gs://{bucket}/{name}")

    if set(groups) != set(SOURCE_GROUPS.values()):
        raise ValueError("Incomplete manifest.")

    statements = []

    for schema in ("bronze", "silver", "gold"):
        statements.append(
            f"CREATE SCHEMA IF NOT EXISTS `{project}.{schema}` OPTIONS(location='US');"
        )

    for table, uris in sorted(groups.items()):
        paths = ",\n    ".join(f"'{uri}'" for uri in sorted(uris))

        statements.append(
            f"CREATE OR REPLACE EXTERNAL TABLE "
            f"`{project}.bronze.{table}_external`\n"
            "OPTIONS (\n"
            "  format = 'PARQUET',\n"
            f"  uris = [\n    {paths}\n  ]\n"
            ");"
        )

        statements.append(
            f"CREATE OR REPLACE TABLE "
            f"`{project}.bronze.{table}` AS\n"
            "SELECT\n"
            "  *,\n"
            "  _FILE_NAME AS _source_object,\n"
            "  CURRENT_TIMESTAMP() AS _loaded_at\n"
            f"FROM `{project}.bronze.{table}_external`;"
        )

    return "\n\n".join(statements)


def generate_transform_sql(project):
    validate_identifier(project)

    content = "\n\n".join(path.read_text() for path in SQL_FILES)

    content = re.sub(
        r"CREATE SCHEMA IF NOT EXISTS \w+;",
        "",
        content,
    )

    content = re.sub(
        r"DECIMAL\(\d+,\s*\d+\)",
        "NUMERIC",
        content,
    )

    def apply_layout(match):
        table = match.group(1)
        layout = TABLE_LAYOUTS.get(table)

        if layout:
            return f"CREATE OR REPLACE TABLE {table}\n{layout}\nAS"

        return match.group(0)

    content = re.sub(
        r"CREATE OR REPLACE TABLE "
        r"((?:silver|gold)\.\w+) AS",
        apply_layout,
        content,
    )

    content = re.sub(
        r"\b((?:bronze|silver|gold)\.\w+)\b",
        lambda match: f"`{project}.{match.group(1)}`",
        content,
    )

    return content.strip()
