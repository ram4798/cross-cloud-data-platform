"""Unit tests for customer activity generation."""

import json
from collections import defaultdict
from datetime import datetime

import pytest

from cross_cloud.generators.events import (
    EVENT_TYPES,
    EventGenerator,
    partition_events,
    serialize_jsonl,
)


@pytest.fixture
def events():
    return EventGenerator(seed=42).generate_events(
        customer_ids=list(range(1, 21)),
        product_ids=list(range(1, 11)),
        count=1000,
    )


def test_event_count(events):
    assert len(events) == 1000


def test_unique_event_ids(events):
    ids = [event["event_id"] for event in events]
    assert len(ids) == len(set(ids))


def test_valid_event_types(events):
    assert all(event["event_type"] in EVENT_TYPES for event in events)


def test_customer_and_product_relationships(events):
    for event in events:
        assert event["customer_id"] in range(1, 21)

        if event["event_type"] == "page_view":
            assert event["product_id"] is None
        else:
            assert event["product_id"] in range(1, 11)


def test_reproducibility():
    first = EventGenerator(42).generate_events([1, 2, 3], [1, 2, 3], 100)

    second = EventGenerator(42).generate_events([1, 2, 3], [1, 2, 3], 100)

    assert first == second


def test_date_partitioning(events):
    partitions = partition_events(events)

    assert sum(len(rows) for rows in partitions.values()) == len(events)

    for date, records in partitions.items():
        for event in records:
            assert event["event_timestamp"][:10] == date


def test_jsonl_serialization(events):
    encoded = serialize_jsonl(events)

    decoded = [json.loads(line) for line in encoded.splitlines()]

    assert decoded == events


def test_session_consistency(events):
    sessions = defaultdict(list)

    for event in events:
        sessions[event["session_id"]].append(event)

    for records in sessions.values():
        assert len({row["customer_id"] for row in records}) == 1

        timestamps = [datetime.fromisoformat(row["event_timestamp"]) for row in records]

        assert timestamps == sorted(timestamps)

        event_types = [row["event_type"] for row in records]

        assert event_types == EVENT_TYPES[: len(records)]


def test_missing_source_ids():
    with pytest.raises(ValueError):
        EventGenerator().generate_events([], [1])
