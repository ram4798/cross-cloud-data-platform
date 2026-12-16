"""Tests for persistent ingestion state."""

from datetime import datetime, timezone

from cross_cloud.extractors.models import Watermark

from cross_cloud.state.store import StateStore


def test_missing_watermark(tmp_path):
    store = StateStore(tmp_path / "state.db")

    assert store.get_watermark("orders") is None


def test_watermark_persistence(tmp_path):
    path = tmp_path / "state.db"

    watermark = Watermark(datetime.now(timezone.utc), 100)

    StateStore(path).save_watermark("orders", watermark)

    assert StateStore(path).get_watermark("orders") == watermark


def test_watermark_update(tmp_path):
    store = StateStore(tmp_path / "state.db")
    timestamp = datetime.now(timezone.utc)

    store.save_watermark("orders", Watermark(timestamp, 100))

    store.save_watermark("orders", Watermark(timestamp, 200))

    assert store.get_watermark("orders").primary_key == 200


def test_processed_object(tmp_path):
    store = StateStore(tmp_path / "state.db")

    assert not store.object_processed("file.jsonl", "v1")

    store.mark_object_processed("file.jsonl", "v1")

    assert store.object_processed("file.jsonl", "v1")


def test_modified_object(tmp_path):
    store = StateStore(tmp_path / "state.db")

    store.mark_object_processed("file.jsonl", "v1")

    assert not store.object_processed("file.jsonl", "v2")


def test_audit_tracking(tmp_path):
    store = StateStore(tmp_path / "state.db")

    store.start_run("run-001", "postgresql")
    store.finish_run("run-001", "SUCCESS", 5000)

    with store.connect() as db:
        result = db.execute(
            """
            SELECT status, records
            FROM ingestion_runs
            WHERE run_id = ?
            """,
            ("run-001",),
        ).fetchone()

    assert result == ("SUCCESS", 5000)


def test_failed_run(tmp_path):
    store = StateStore(tmp_path / "state.db")

    store.start_run("run-002", "s3")

    store.finish_run("run-002", "FAILED", 0, "Test failure")

    with store.connect() as db:
        result = db.execute(
            """
            SELECT status, error
            FROM ingestion_runs
            WHERE run_id = ?
            """,
            ("run-002",),
        ).fetchone()

    assert result == ("FAILED", "Test failure")
