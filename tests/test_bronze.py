"""Tests for manifest-driven Bronze warehouse ingestion."""

from unittest.mock import MagicMock

import duckdb
import pytest

from cross_cloud.storage.gcs import sha256_bytes
from cross_cloud.storage.manifest import (
    build_manifest,
    describe_file,
    serialize_manifest,
)
from cross_cloud.storage.parquet import write_parquet
from cross_cloud.warehouse.bronze import (
    SOURCE_GROUPS,
    load_bronze,
    load_manifest,
)


@pytest.fixture
def warehouse_source(tmp_path):
    root = tmp_path / "raw"
    objects = {}
    entries = []

    for prefix, table in SOURCE_GROUPS.items():
        relative = prefix.removeprefix("raw/")
        path = root / relative / "sample.parquet"

        key = {
            "customers": "customer_id",
            "products": "product_id",
            "orders": "order_id",
            "order_items": "order_item_id",
            "payments": "payment_id",
            "events": "event_id",
        }[table]

        value = "event-1" if table == "events" else 1

        write_parquet([{key: value}], path)

        entry = describe_file(path, root)
        entries.append(entry)
        objects[entry["object_name"]] = path.read_bytes()

    manifest = build_manifest(entries)
    content = serialize_manifest(manifest)
    name = f"manifests/{sha256_bytes(content)}.json"

    objects[name] = content

    destination = MagicMock()

    def get_blob(name):
        blob = MagicMock()
        blob.download_as_bytes.return_value = objects[name]
        return blob

    destination.bucket.blob.side_effect = get_blob

    return destination, name, objects


def test_valid_manifest(warehouse_source):
    destination, name, _ = warehouse_source

    manifest, digest = load_manifest(destination, name)

    assert manifest["file_count"] == 6
    assert manifest["record_count"] == 6
    assert digest in name


def test_invalid_manifest_checksum(warehouse_source):
    destination, name, objects = warehouse_source

    objects[name] = b"corrupted manifest"

    with pytest.raises(ValueError, match="checksum"):
        load_manifest(destination, name)


def test_bronze_loading(warehouse_source, tmp_path):
    destination, name, _ = warehouse_source

    database = tmp_path / "warehouse.duckdb"

    result = load_bronze(destination, name, database)

    assert result["records"] == 6
    assert result["files"] == 6
    assert len(result["tables"]) == 6


def test_bronze_rerun(warehouse_source, tmp_path):
    destination, name, _ = warehouse_source

    database = tmp_path / "warehouse.duckdb"

    load_bronze(destination, name, database)
    load_bronze(destination, name, database)

    with duckdb.connect(str(database)) as db:
        count = db.execute("SELECT COUNT(*) FROM bronze.orders").fetchone()[0]

        history = db.execute("SELECT COUNT(*) FROM bronze.load_history").fetchone()[0]

    assert count == 1
    assert history == 1


def test_corrupted_parquet_rejected(warehouse_source, tmp_path):
    destination, name, objects = warehouse_source

    key = next(key for key in objects if key.endswith(".parquet"))

    objects[key] = b"corrupted parquet"

    with pytest.raises(ValueError, match="checksum"):
        load_bronze(
            destination,
            name,
            tmp_path / "warehouse.duckdb",
        )
