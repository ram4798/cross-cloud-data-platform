"""Manifest-driven Bronze warehouse loading."""

import json
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow.parquet as pq

from cross_cloud.storage.gcs import sha256_bytes

SOURCE_GROUPS = {
    "raw/postgresql/customers": "customers",
    "raw/postgresql/products": "products",
    "raw/postgresql/orders": "orders",
    "raw/postgresql/order_items": "order_items",
    "raw/postgresql/payments": "payments",
    "raw/s3/events": "events",
}


def load_manifest(destination, manifest_name):
    content = destination.bucket.blob(manifest_name).download_as_bytes()

    digest = sha256_bytes(content)

    if manifest_name != f"manifests/{digest}.json":
        raise ValueError("Manifest checksum mismatch.")

    manifest = json.loads(content)

    if manifest["schema_version"] != 1:
        raise ValueError("Unsupported manifest version.")

    entries = manifest["files"]

    names = [entry["object_name"] for entry in entries]

    if len(names) != len(set(names)):
        raise ValueError("Duplicate manifest objects.")

    if len(entries) != manifest["file_count"]:
        raise ValueError("Manifest file count mismatch.")

    if sum(e["records"] for e in entries) != manifest["record_count"]:
        raise ValueError("Manifest record count mismatch.")

    if sum(e["bytes"] for e in entries) != manifest["total_bytes"]:
        raise ValueError("Manifest byte count mismatch.")

    return manifest, digest


def load_bronze(destination, manifest_name, database):
    manifest, manifest_id = load_manifest(destination, manifest_name)

    database = Path(database)
    database.parent.mkdir(parents=True, exist_ok=True)

    groups = defaultdict(list)
    mapping = []

    with TemporaryDirectory() as directory:
        directory = Path(directory)

        for index, entry in enumerate(manifest["files"]):
            name = entry["object_name"]

            prefix = name.rsplit("/", 1)[0]

            if prefix not in SOURCE_GROUPS:
                raise ValueError(f"Unsupported source: {name}")

            table = SOURCE_GROUPS[prefix]

            content = destination.bucket.blob(name).download_as_bytes()

            if sha256_bytes(content) != entry["sha256"]:
                raise ValueError(f"File checksum mismatch: {name}")

            if len(content) != entry["bytes"]:
                raise ValueError(f"File size mismatch: {name}")

            path = directory / f"{index}.parquet"
            path.write_bytes(content)

            records = pq.read_metadata(path).num_rows

            if records != entry["records"]:
                raise ValueError(f"Row count mismatch: {name}")

            groups[table].append(str(path))
            mapping.append((str(path), name))

        if set(groups) != set(SOURCE_GROUPS.values()):
            raise ValueError("Incomplete source snapshot.")

        counts = {}

        with duckdb.connect(str(database)) as connection:
            connection.execute("BEGIN TRANSACTION")

            try:
                connection.execute("CREATE SCHEMA IF NOT EXISTS bronze")

                connection.execute("""
                    CREATE TEMP TABLE file_mapping (
                        file_path VARCHAR,
                        object_name VARCHAR
                    )
                """)

                connection.executemany(
                    "INSERT INTO file_mapping VALUES (?, ?)",
                    mapping,
                )

                for table, files in sorted(groups.items()):
                    connection.execute(
                        f"""
                        CREATE OR REPLACE TABLE bronze.{table} AS
                        SELECT
                            p.* EXCLUDE (filename),
                            m.object_name AS _source_object,
                            ? AS _manifest_id,
                            CURRENT_TIMESTAMP AS _loaded_at
                        FROM read_parquet(
                            ?,
                            union_by_name = true,
                            filename = true
                        ) AS p
                        JOIN file_mapping AS m
                            ON p.filename = m.file_path
                        """,
                        [manifest_id, files],
                    )

                    counts[table] = connection.execute(
                        f"SELECT COUNT(*) FROM bronze.{table}"
                    ).fetchone()[0]

                if sum(counts.values()) != manifest["record_count"]:
                    raise RuntimeError("Bronze reconciliation failed.")

                connection.execute("""
                    CREATE TABLE IF NOT EXISTS bronze.load_history (
                        manifest_id VARCHAR PRIMARY KEY,
                        file_count BIGINT,
                        record_count BIGINT,
                        loaded_at TIMESTAMPTZ
                    )
                """)

                connection.execute(
                    """
                    INSERT INTO bronze.load_history
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT (manifest_id) DO NOTHING
                    """,
                    [
                        manifest_id,
                        manifest["file_count"],
                        manifest["record_count"],
                    ],
                )

                connection.execute("COMMIT")

            except Exception:
                connection.execute("ROLLBACK")
                raise

    return {
        "manifest_id": manifest_id,
        "tables": counts,
        "files": manifest["file_count"],
        "records": sum(counts.values()),
    }
