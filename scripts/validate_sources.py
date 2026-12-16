"""Validate the complete local baseline source dataset."""

import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from pydantic import ValidationError
from seed_s3 import create_s3_client

from cross_cloud.quality.checks import QualityReport
from cross_cloud.quality.events import CustomerEvent

EXPECTED_COUNTS = {
    "customers": 1000,
    "products": 200,
    "orders": 5000,
    "order_items": 15000,
    "payments": 5000,
}


def validate_postgres(report):
    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    ) as connection:
        for table, expected in EXPECTED_COUNTS.items():
            actual = connection.execute(
                sql.SQL("SELECT COUNT(*) FROM ecommerce.{}").format(
                    sql.Identifier(table)
                )
            ).fetchone()[0]

            report.check(
                f"PostgreSQL {table} count",
                expected,
                actual,
            )

        queries = {
            "Duplicate customer emails": """
                SELECT COUNT(*) FROM (
                    SELECT email
                    FROM ecommerce.customers
                    GROUP BY email
                    HAVING COUNT(*) > 1
                ) duplicates
            """,
            "Orphan orders": """
                SELECT COUNT(*)
                FROM ecommerce.orders o
                LEFT JOIN ecommerce.customers c
                    ON o.customer_id = c.customer_id
                WHERE c.customer_id IS NULL
            """,
            "Orphan order items": """
                SELECT COUNT(*)
                FROM ecommerce.order_items i
                LEFT JOIN ecommerce.orders o
                    ON i.order_id = o.order_id
                LEFT JOIN ecommerce.products p
                    ON i.product_id = p.product_id
                WHERE o.order_id IS NULL
                    OR p.product_id IS NULL
            """,
            "Orders without payments": """
                SELECT COUNT(*)
                FROM ecommerce.orders o
                LEFT JOIN ecommerce.payments p
                    ON o.order_id = p.order_id
                WHERE p.payment_id IS NULL
            """,
            "Invalid order item counts": """
                SELECT COUNT(*) FROM (
                    SELECT o.order_id
                    FROM ecommerce.orders o
                    LEFT JOIN ecommerce.order_items i
                        ON o.order_id = i.order_id
                    GROUP BY o.order_id
                    HAVING COUNT(i.order_item_id) <> 3
                ) invalid_orders
            """,
            "Payment amount mismatches": """
                SELECT COUNT(*)
                FROM ecommerce.payments p
                LEFT JOIN (
                    SELECT order_id,
                        SUM(quantity * unit_price) AS total
                    FROM ecommerce.order_items
                    GROUP BY order_id
                ) i ON p.order_id = i.order_id
                WHERE p.amount IS DISTINCT FROM i.total
            """,
        }

        for name, query in queries.items():
            actual = connection.execute(query).fetchone()[0]
            report.check(name, 0, actual)

        customers = {
            row[0]
            for row in connection.execute("SELECT customer_id FROM ecommerce.customers")
        }

        products = {
            row[0]
            for row in connection.execute("SELECT product_id FROM ecommerce.products")
        }

    return customers, products


def validate_s3(report, customers, products):
    client = create_s3_client()
    bucket = os.environ["AWS_S3_BUCKET"]

    paginator = client.get_paginator("list_objects_v2")

    counters = Counter()
    event_ids = set()
    dates = set()

    expected_keys = {
        f"events/event_date=2026-06-{day:02d}/events.jsonl" for day in range(1, 31)
    }

    actual_keys = set()

    for page in paginator.paginate(
        Bucket=bucket,
        Prefix="events/",
    ):
        for item in page.get("Contents", []):
            key = item["Key"]

            if not key.endswith(".jsonl"):
                continue

            actual_keys.add(key)
            counters["files"] += 1

            partition_date = key.split("/")[1].replace("event_date=", "")

            dates.add(partition_date)

            response = client.get_object(
                Bucket=bucket,
                Key=key,
            )

            body = response["Body"]

            try:
                lines = body.read().splitlines()
            finally:
                body.close()

            metadata = response["Metadata"]

            if metadata.get("record-count") != str(len(lines)):
                counters["metadata_mismatches"] += 1

            if metadata.get("schema-version") != "1":
                counters["metadata_mismatches"] += 1

            for line in lines:
                counters["events"] += 1

                try:
                    event = CustomerEvent.model_validate_json(line)
                except ValidationError:
                    counters["invalid_schema"] += 1
                    continue

                if event.event_id in event_ids:
                    counters["duplicates"] += 1

                event_ids.add(event.event_id)

                if event.customer_id not in customers:
                    counters["invalid_customers"] += 1

                if event.product_id is not None and event.product_id not in products:
                    counters["invalid_products"] += 1

                event_date = event.event_timestamp.date()

                if event_date.isoformat() != partition_date:
                    counters["partition_mismatches"] += 1

    report.check("S3 JSONL files", 30, counters["files"])
    report.check("S3 daily partitions", 30, len(dates))
    report.check(
        "S3 missing or unexpected partition files",
        0,
        len(expected_keys.symmetric_difference(actual_keys)),
    )

    report.check("S3 event count", 20000, counters["events"])

    report.check("S3 unique event IDs", 20000, len(event_ids))

    for metric in [
        "duplicates",
        "invalid_schema",
        "invalid_customers",
        "invalid_products",
        "partition_mismatches",
        "metadata_mismatches",
    ]:
        report.check(f"S3 {metric}", 0, counters[metric])


def main():
    load_dotenv()

    if os.environ.get("APP_ENV") != "local":
        raise RuntimeError("Local environment required.")

    if os.environ["POSTGRES_HOST"] not in {"localhost", "127.0.0.1"}:
        raise RuntimeError("Local PostgreSQL required.")

    if os.environ["AWS_ENDPOINT_URL"] != ("http://127.0.0.1:15000"):
        raise RuntimeError("Local S3 emulator required.")

    report = QualityReport()

    customers, products = validate_postgres(report)

    validate_s3(report, customers, products)

    summary = report.summary()
    summary["validated_at"] = datetime.now(timezone.utc).isoformat()

    output = Path("data/quality/source_quality_report.json")
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(json.dumps(summary, indent=2))

    print("\n===== SOURCE QUALITY SUMMARY =====")
    print("Total checks:", summary["total_checks"])
    print("Passed checks:", summary["passed_checks"])
    print("Failed checks:", summary["failed_checks"])
    print("Status:", summary["status"])
    print("Report:", output)

    report.require_success()


if __name__ == "__main__":
    main()
