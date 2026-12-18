"""S3 object discovery and customer event extraction."""

from dataclasses import dataclass
from datetime import datetime

import boto3
from botocore.config import Config

from cross_cloud.logging_utils import get_logger
from cross_cloud.quality.events import CustomerEvent

logger = get_logger("extractors.s3")


@dataclass(frozen=True)
class S3Object:
    key: str
    etag: str
    size: int
    last_modified: datetime


class S3Extractor:
    def __init__(self, settings):
        self.settings = settings

        if getattr(settings, "app_env", "local") == "cloud":
            if settings.aws_endpoint_url:
                raise ValueError("Cloud S3 cannot use an emulator.")

            self.client = boto3.client(
                "s3",
                region_name=settings.aws_default_region,
                config=Config(
                    connect_timeout=5,
                    read_timeout=30,
                    ignore_configured_endpoint_urls=True,
                    retries={
                        "mode": "standard",
                        "total_max_attempts": 4,
                    },
                ),
            )
            return

        self.client = boto3.client(
            "s3",
            endpoint_url=settings.aws_endpoint_url,
            aws_access_key_id=(settings.aws_access_key_id.get_secret_value()),
            aws_secret_access_key=(settings.aws_secret_access_key.get_secret_value()),
            region_name=settings.aws_default_region,
            config=Config(
                connect_timeout=5,
                read_timeout=30,
                retries={
                    "mode": "standard",
                    "total_max_attempts": 4,
                },
                s3={"addressing_style": "path"},
            ),
        )

    def discover(self, prefix="events/"):
        paginator = self.client.get_paginator("list_objects_v2")

        for page in paginator.paginate(
            Bucket=self.settings.aws_s3_bucket,
            Prefix=prefix,
        ):
            for item in page.get("Contents", []):
                if item["Key"].endswith(".jsonl"):
                    yield S3Object(
                        key=item["Key"],
                        etag=item["ETag"],
                        size=item["Size"],
                        last_modified=item["LastModified"],
                    )

    def extract(self, source_object):
        response = self.client.get_object(
            Bucket=self.settings.aws_s3_bucket,
            Key=source_object.key,
            IfMatch=source_object.etag,
        )

        records = []
        body = response["Body"]

        try:
            for line in body.iter_lines():
                event = CustomerEvent.model_validate_json(line)

                expected_partition = f"event_date={event.event_timestamp.date()}"

                if expected_partition not in (source_object.key.split("/")):
                    raise ValueError("Event partition date mismatch.")

                records.append(event.model_dump(mode="python"))
        finally:
            body.close()

        expected = response["Metadata"].get("record-count")

        if expected is not None:
            if len(records) != int(expected):
                raise ValueError("S3 object record count mismatch.")

        logger.info(
            "S3 object extracted",
            extra={
                "source": "s3",
                "records": len(records),
                "status": "success",
            },
        )

        return records
