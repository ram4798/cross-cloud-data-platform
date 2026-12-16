"""Unit tests for S3 source extraction."""

import json
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from cross_cloud.extractors.s3 import S3Extractor, S3Object
from cross_cloud.generators.events import EventGenerator
from cross_cloud.settings import load_settings


@pytest.fixture
def extractor():
    instance = S3Extractor(load_settings(".env.example"))
    instance.client = MagicMock()
    return instance


def test_object_discovery(extractor):
    paginator = extractor.client.get_paginator.return_value

    paginator.paginate.return_value = [
        {
            "Contents": [
                {
                    "Key": "events/test.jsonl",
                    "ETag": '"123"',
                    "Size": 100,
                    "LastModified": datetime.now(timezone.utc),
                },
                {"Key": "events/readme.txt"},
            ]
        },
        {"Contents": []},
    ]

    objects = list(extractor.discover())

    assert len(objects) == 1
    assert objects[0].key == "events/test.jsonl"


def test_event_extraction(extractor):
    event = EventGenerator().generate_events([1], [1], count=1)[0]

    date = event["event_timestamp"][:10]

    source_object = S3Object(
        key=f"events/event_date={date}/events.jsonl",
        etag='"123"',
        size=100,
        last_modified=datetime.now(timezone.utc),
    )

    body = MagicMock()
    body.iter_lines.return_value = [json.dumps(event).encode()]

    extractor.client.get_object.return_value = {
        "Body": body,
        "Metadata": {"record-count": "1"},
    }

    assert len(extractor.extract(source_object)) == 1

    body.close.assert_called_once()


def test_invalid_event_rejected(extractor):
    source_object = S3Object(
        key="events/event_date=2026-06-01/events.jsonl",
        etag='"123"',
        size=100,
        last_modified=datetime.now(timezone.utc),
    )

    body = MagicMock()
    body.iter_lines.return_value = [b'{"invalid": true}']

    extractor.client.get_object.return_value = {
        "Body": body,
        "Metadata": {},
    }

    with pytest.raises(ValueError):
        extractor.extract(source_object)

    body.close.assert_called_once()
