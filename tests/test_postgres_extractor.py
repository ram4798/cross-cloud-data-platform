"""Unit tests for PostgreSQL extraction."""

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from cross_cloud.extractors.metadata import (
    SOURCE_TABLES,
    get_table_config,
)
from cross_cloud.extractors.models import ExtractionBatch, Watermark
from cross_cloud.extractors.postgres import PostgresExtractor
from cross_cloud.settings import load_settings

TIMESTAMP = datetime(2026, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def extractor():
    return PostgresExtractor(load_settings(".env.example"))


def test_supported_tables():
    assert len(SOURCE_TABLES) == 5


def test_invalid_table():
    with pytest.raises(ValueError):
        get_table_config("unknown_table")


def test_watermark_serialization():
    watermark = Watermark(TIMESTAMP, 100)

    assert watermark.as_dict() == {
        "timestamp": TIMESTAMP.isoformat(),
        "primary_key": 100,
    }


def test_watermark_ordering():
    assert Watermark(TIMESTAMP, 1) < Watermark(TIMESTAMP, 2)


def test_naive_timestamp_rejected():
    with pytest.raises(ValueError):
        Watermark(datetime(2026, 1, 1), 1)


def test_negative_primary_key():
    with pytest.raises(ValueError):
        Watermark(TIMESTAMP, -1)


def test_full_query(extractor):
    query, parameters = extractor.build_query("orders")

    assert "WHERE" not in query.as_string()
    assert "ORDER BY" in query.as_string()
    assert parameters == [extractor.settings.ingestion_batch_size]


def test_incremental_query(extractor):
    watermark = Watermark(TIMESTAMP, 100)

    query, parameters = extractor.build_query("orders", watermark)

    assert "WHERE" in query.as_string()
    assert parameters == [
        TIMESTAMP,
        100,
        extractor.settings.ingestion_batch_size,
    ]


def test_batch_record_count():
    batch = ExtractionBatch(
        table="orders",
        batch_number=1,
        records=[{"order_id": 1}, {"order_id": 2}],
        watermark=Watermark(TIMESTAMP, 2),
    )

    assert batch.record_count == 2


def test_extract_multiple_batches(extractor, monkeypatch):
    connection = MagicMock()
    connection.__enter__.return_value = connection

    cursor = connection.cursor.return_value.__enter__.return_value

    cursor.fetchall.side_effect = [
        [
            {"order_id": 1, "updated_at": TIMESTAMP},
            {"order_id": 2, "updated_at": TIMESTAMP},
        ],
        [
            {"order_id": 3, "updated_at": TIMESTAMP},
        ],
        [],
    ]

    monkeypatch.setattr(extractor, "connect", lambda: connection)

    batches = list(extractor.extract("orders"))

    assert len(batches) == 2
    assert sum(batch.record_count for batch in batches) == 3
    assert batches[-1].watermark.primary_key == 3

    second_query = cursor.execute.call_args_list[1]
    assert second_query.args[1][:2] == [TIMESTAMP, 2]


def test_empty_extraction(extractor, monkeypatch):
    connection = MagicMock()
    connection.__enter__.return_value = connection

    cursor = connection.cursor.return_value.__enter__.return_value

    cursor.fetchall.return_value = []

    monkeypatch.setattr(extractor, "connect", lambda: connection)

    assert list(extractor.extract("orders")) == []
