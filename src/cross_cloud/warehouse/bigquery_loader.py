"""Manifest-verified BigQuery snapshot ingestion."""

import logging
import re
from collections import defaultdict
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq
from google.cloud import bigquery

from cross_cloud.storage.gcs import sha256_bytes
from cross_cloud.warehouse.bigquery_sql import validate_identifier
from cross_cloud.warehouse.bronze import SOURCE_GROUPS, load_manifest

logger = logging.getLogger(__name__)


def verify_manifest_files(destination, manifest):
    """Verify checksums, file sizes, source groups and row counts."""

    groups = defaultdict(list)

    for entry in manifest["files"]:
        name = entry["object_name"]
        prefix, filename = name.rsplit("/", 1)

        if prefix not in SOURCE_GROUPS:
            raise ValueError(f"Unsupported source: {name}")

        if not re.fullmatch(r"[a-f0-9]{64}\.parquet", filename):
            raise ValueError(f"Invalid Parquet filename: {filename}")

        content = destination.bucket.blob(name).download_as_bytes()

        if sha256_bytes(content) != entry["sha256"]:
            raise ValueError(f"File checksum mismatch: {name}")

        if len(content) != entry["bytes"]:
            raise ValueError(f"File size mismatch: {name}")

        rows = pq.read_metadata(pa.BufferReader(content)).num_rows

        if rows != entry["records"]:
            raise ValueError(f"File row count mismatch: {name}")

        groups[SOURCE_GROUPS[prefix]].append(entry)

    if set(groups) != set(SOURCE_GROUPS.values()):
        raise ValueError("Incomplete source snapshot.")

    return groups


def load_bigquery(destination, manifest_name, settings, client=None):
    """Publish a verified snapshot into pre-provisioned BigQuery datasets."""

    if settings.app_env != "cloud":
        raise ValueError("BigQuery loading requires cloud mode.")

    project = settings.bigquery_project_id
    dataset = settings.bigquery_raw_dataset
    bucket = destination.bucket.name
    location = settings.bigquery_location

    validate_identifier(project)
    validate_identifier(bucket)

    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,1023}", dataset):
        raise ValueError("Invalid BigQuery dataset name.")

    manifest, manifest_id = load_manifest(destination, manifest_name)

    groups = verify_manifest_files(destination, manifest)

    if client is None:
        client = bigquery.Client(
            project=project,
            location=location,
        )

    namespace = f"{project}.{dataset}"

    metadata = client.get_dataset(namespace)

    if metadata.location.upper() != location.upper():
        raise ValueError("BigQuery dataset location mismatch.")

    run_id = uuid4().hex

    temporary_tables = []
    staged = {}
    counts = {}

    def query(statement, parameters=None):
        config = bigquery.QueryJobConfig(query_parameters=parameters or [])

        return client.query(
            statement,
            job_config=config,
            location=location,
        ).result()

    try:
        for table, entries in sorted(groups.items()):
            external_name = f"{namespace}._ext_{table}_{run_id}"

            stage_name = f"{namespace}._stage_{table}_{run_id}"

            temporary_tables.extend(
                [
                    external_name,
                    stage_name,
                ]
            )

            external_config = bigquery.ExternalConfig("PARQUET")

            external_config.source_uris = [
                f"gs://{bucket}/{entry['object_name']}" for entry in entries
            ]

            external_config.autodetect = True

            external_table = bigquery.Table(external_name)
            external_table.external_data_configuration = external_config

            client.create_table(external_table)

            query(
                f"""
                CREATE TABLE `{stage_name}`
                OPTIONS(
                    expiration_timestamp=
                        TIMESTAMP_ADD(
                            CURRENT_TIMESTAMP(),
                            INTERVAL 1 DAY
                        )
                )
                AS SELECT
                    *,
                    REGEXP_REPLACE(
                        _FILE_NAME, r'^gs://[^/]+/', ''
                    ) AS _source_object,
                    @manifest_id AS _manifest_id,
                    CURRENT_TIMESTAMP() AS _loaded_at
                FROM `{external_name}`
                """,
                [bigquery.ScalarQueryParameter("manifest_id", "STRING", manifest_id)],
            )

            result = query(f"SELECT COUNT(*) AS records FROM `{stage_name}`")

            count = next(iter(result))["records"]

            expected = sum(entry["records"] for entry in entries)

            if count != expected:
                raise RuntimeError(
                    f"BigQuery reconciliation failed for {table}: {count} != {expected}"
                )

            staged[table] = stage_name
            counts[table] = count

        if sum(counts.values()) != manifest["record_count"]:
            raise RuntimeError("Manifest record reconciliation failed.")

        history = f"{namespace}.load_history"

        query(f"""
            CREATE TABLE IF NOT EXISTS `{history}` (
                manifest_id STRING,
                file_count INT64,
                record_count INT64,
                loaded_at TIMESTAMP
            )
        """)

        for table, stage_name in staged.items():
            target = f"{namespace}.{table}"

            query(f"""
                CREATE TABLE IF NOT EXISTS `{target}` AS
                SELECT * FROM `{stage_name}` WHERE FALSE
            """)

        statements = ["BEGIN TRANSACTION;"]

        for table, stage_name in staged.items():
            target = f"{namespace}.{table}"

            statements.extend(
                [
                    f"DELETE FROM `{target}` WHERE TRUE;",
                    f"INSERT INTO `{target}` SELECT * FROM `{stage_name}`;",
                ]
            )

        statements.append(f"""
            MERGE `{history}` AS target
            USING (
                SELECT
                    @manifest_id AS manifest_id,
                    @file_count AS file_count,
                    @record_count AS record_count
            ) AS source
            ON target.manifest_id = source.manifest_id
            WHEN NOT MATCHED THEN
                INSERT (
                    manifest_id,
                    file_count,
                    record_count,
                    loaded_at
                )
                VALUES (
                    source.manifest_id,
                    source.file_count,
                    source.record_count,
                    CURRENT_TIMESTAMP()
                );
        """)

        statements.append("COMMIT TRANSACTION;")

        query(
            "\n".join(statements),
            [
                bigquery.ScalarQueryParameter("manifest_id", "STRING", manifest_id),
                bigquery.ScalarQueryParameter(
                    "file_count", "INT64", manifest["file_count"]
                ),
                bigquery.ScalarQueryParameter(
                    "record_count", "INT64", manifest["record_count"]
                ),
            ],
        )

    finally:
        for name in temporary_tables:
            try:
                client.delete_table(name, not_found_ok=True)
            except Exception:
                logger.warning(
                    "Could not remove staging table %s",
                    name,
                    exc_info=True,
                )

    return {
        "manifest_id": manifest_id,
        "tables": counts,
        "files": manifest["file_count"],
        "records": sum(counts.values()),
    }
