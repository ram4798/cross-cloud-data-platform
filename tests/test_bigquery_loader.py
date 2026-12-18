from types import SimpleNamespace
from unittest.mock import Mock

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from cross_cloud.storage.gcs import sha256_bytes
from cross_cloud.storage.manifest import build_manifest, serialize_manifest
from cross_cloud.warehouse.bigquery_loader import load_bigquery
from cross_cloud.warehouse.bronze import SOURCE_GROUPS


@pytest.fixture
def cloud_fixture():
    sink = pa.BufferOutputStream()

    pq.write_table(pa.table({"id": [1]}), sink)

    content = sink.getvalue().to_pybytes()

    objects = {}
    entries = []

    for index, prefix in enumerate(SOURCE_GROUPS):
        name = f"{prefix}/{index:064x}.parquet"

        objects[name] = content

        entries.append(
            {
                "object_name": name,
                "sha256": sha256_bytes(content),
                "bytes": len(content),
                "records": 1,
            }
        )

    manifest = build_manifest(entries)
    payload = serialize_manifest(manifest)

    manifest_name = f"manifests/{sha256_bytes(payload)}.json"

    objects[manifest_name] = payload

    destination = Mock()
    destination.bucket.name = "example-raw-bucket"

    def blob(name):
        result = Mock()
        result.download_as_bytes.return_value = objects[name]
        return result

    destination.bucket.blob.side_effect = blob

    settings = SimpleNamespace(
        app_env="cloud",
        bigquery_project_id="example-test-project",
        bigquery_raw_dataset="bronze",
        bigquery_location="US",
    )

    client = Mock()
    client.get_dataset.return_value.location = "US"

    def execute(statement, **kwargs):
        job = Mock()

        if statement.startswith("SELECT COUNT(*) AS records"):
            job.result.return_value = [{"records": 1}]
        else:
            job.result.return_value = []

        return job

    client.query.side_effect = execute

    return destination, manifest_name, settings, client, objects


def test_bigquery_snapshot_load(cloud_fixture):
    destination, name, settings, client, _ = cloud_fixture

    result = load_bigquery(
        destination,
        name,
        settings,
        client=client,
    )

    assert result["records"] == 6
    assert result["files"] == 6
    assert len(result["tables"]) == 6
    assert client.create_table.call_count == 6
    assert client.delete_table.call_count == 12

    statements = [call.args[0] for call in client.query.call_args_list]

    transaction = next(
        sql for sql in statements if sql.startswith("BEGIN TRANSACTION;")
    )

    assert transaction.count("DELETE FROM") == 6
    assert transaction.count("INSERT INTO") == 6
    assert "load_history" in transaction
    assert "COMMIT TRANSACTION;" in transaction

    assert any("_source_object" in sql for sql in statements)
    assert any("_manifest_id" in sql for sql in statements)


def test_invalid_checksum_prevents_bigquery_write(cloud_fixture):
    destination, name, settings, client, objects = cloud_fixture

    object_name = next(key for key in objects if key.endswith(".parquet"))

    objects[object_name] = b"invalid content"

    with pytest.raises(ValueError, match="checksum mismatch"):
        load_bigquery(
            destination,
            name,
            settings,
            client=client,
        )

    client.create_table.assert_not_called()
    client.query.assert_not_called()


def test_failed_reconciliation_prevents_publication(cloud_fixture):
    destination, name, settings, client, _ = cloud_fixture

    def execute(statement, **kwargs):
        job = Mock()
        job.result.return_value = [{"records": 0}]
        return job

    client.query.side_effect = execute

    with pytest.raises(RuntimeError, match="reconciliation failed"):
        load_bigquery(
            destination,
            name,
            settings,
            client=client,
        )

    statements = [call.args[0] for call in client.query.call_args_list]

    assert not any("BEGIN TRANSACTION" in sql for sql in statements)

    assert client.delete_table.called


def test_bigquery_rejects_local_mode(cloud_fixture):
    destination, name, settings, client, _ = cloud_fixture

    settings.app_env = "local"

    with pytest.raises(ValueError, match="requires cloud mode"):
        load_bigquery(
            destination,
            name,
            settings,
            client=client,
        )

    client.query.assert_not_called()
