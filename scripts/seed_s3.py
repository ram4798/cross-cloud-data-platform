"""Populate the local S3 emulator with customer activity."""

import os

import boto3
import psycopg
from botocore.config import Config
from dotenv import load_dotenv

from cross_cloud.generators.events import (
    EventGenerator,
    partition_events,
    serialize_jsonl,
)


def get_source_ids():
    """Retrieve existing customer and product IDs."""

    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    ) as connection:
        customers = connection.execute(
            "SELECT customer_id FROM ecommerce.customers ORDER BY customer_id"
        ).fetchall()

        products = connection.execute(
            "SELECT product_id FROM ecommerce.products ORDER BY product_id"
        ).fetchall()

    return (
        [row[0] for row in customers],
        [row[0] for row in products],
    )


def create_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=os.environ["AWS_ENDPOINT_URL"],
        aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
        region_name=os.environ["AWS_DEFAULT_REGION"],
        config=Config(
            connect_timeout=5,
            read_timeout=30,
            retries={"max_attempts": 3},
            s3={"addressing_style": "path"},
        ),
    )


def main():
    load_dotenv()

    if os.environ.get("APP_ENV") != "local":
        raise RuntimeError("Local environment required.")

    if os.environ["AWS_ENDPOINT_URL"] != ("http://127.0.0.1:15000"):
        raise RuntimeError("Local S3 emulator required.")

    if os.environ["POSTGRES_HOST"] not in {"localhost", "127.0.0.1"}:
        raise RuntimeError("Local PostgreSQL required.")

    customer_ids, product_ids = get_source_ids()

    events = EventGenerator(seed=42).generate_events(
        customer_ids,
        product_ids,
        count=20000,
    )

    partitions = partition_events(events)

    client = create_s3_client()
    bucket = os.environ["AWS_S3_BUCKET"]

    existing_buckets = {item["Name"] for item in client.list_buckets()["Buckets"]}

    if bucket not in existing_buckets:
        client.create_bucket(Bucket=bucket)
        print(f"Created bucket: {bucket}")

    total_records = 0

    for date, records in partitions.items():
        key = f"events/event_date={date}/events.jsonl"

        client.put_object(
            Bucket=bucket,
            Key=key,
            Body=serialize_jsonl(records),
            ContentType="application/x-ndjson",
            Metadata={
                "record-count": str(len(records)),
                "schema-version": "1",
            },
        )

        total_records += len(records)

        print(f"[PASS] {key}: {len(records)} records")

    print(f"Total uploaded files: {len(partitions)}")
    print(f"Total uploaded events: {total_records}")
    print("S3 source generation completed.")


if __name__ == "__main__":
    main()
