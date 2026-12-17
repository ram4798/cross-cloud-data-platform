"""Unit tests for GCS storage and manifests."""

from unittest.mock import MagicMock

import pytest

from cross_cloud.storage.gcs import (
    GCSStorage,
    sha256_bytes,
)
from cross_cloud.storage.manifest import (
    build_manifest,
    describe_file,
    serialize_manifest,
)
from cross_cloud.storage.parquet import write_parquet


@pytest.fixture
def destination():
    instance = GCSStorage.__new__(GCSStorage)
    instance.client = MagicMock()
    instance.bucket = MagicMock()
    return instance


def test_checksum():
    assert sha256_bytes(b"abc") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_new_upload(destination):
    blob = destination.bucket.blob.return_value

    blob.exists.return_value = False
    blob.download_as_bytes.return_value = b"data"

    result = destination.upload_verified(
        "raw/test.parquet",
        b"data",
        "application/octet-stream",
    )

    assert result["uploaded"] is True
    blob.upload_from_string.assert_called_once()


def test_existing_object_skipped(destination):
    blob = destination.bucket.blob.return_value

    blob.exists.return_value = True
    blob.download_as_bytes.return_value = b"data"

    result = destination.upload_verified(
        "raw/test.parquet",
        b"data",
        "application/octet-stream",
    )

    assert result["uploaded"] is False
    blob.upload_from_string.assert_not_called()


def test_checksum_mismatch(destination):
    blob = destination.bucket.blob.return_value

    blob.exists.return_value = True
    blob.download_as_bytes.return_value = b"corrupt"

    with pytest.raises(RuntimeError):
        destination.upload_verified(
            "raw/test.parquet",
            b"data",
            "application/octet-stream",
        )


def test_describe_parquet(tmp_path):
    path = write_parquet(
        [{"order_id": 1}, {"order_id": 2}],
        tmp_path / "orders.parquet",
    )

    result = describe_file(path, tmp_path)

    assert result["records"] == 2
    assert result["object_name"] == "raw/orders.parquet"
    assert result["bytes"] == path.stat().st_size


def test_manifest_totals():
    entries = [
        {
            "object_name": "raw/a.parquet",
            "records": 10,
            "bytes": 100,
        },
        {
            "object_name": "raw/b.parquet",
            "records": 20,
            "bytes": 200,
        },
    ]

    manifest = build_manifest(entries)

    assert manifest["file_count"] == 2
    assert manifest["record_count"] == 30
    assert manifest["total_bytes"] == 300


def test_manifest_deterministic():
    entries = [
        {
            "object_name": "raw/b.parquet",
            "records": 20,
            "bytes": 200,
        },
        {
            "object_name": "raw/a.parquet",
            "records": 10,
            "bytes": 100,
        },
    ]

    assert serialize_manifest(build_manifest(entries)) == serialize_manifest(
        build_manifest(list(reversed(entries)))
    )
