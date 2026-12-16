"""Unit tests for data quality validation."""

import pytest
from pydantic import ValidationError

from cross_cloud.generators.events import EventGenerator
from cross_cloud.quality.checks import QualityReport
from cross_cloud.quality.events import CustomerEvent


@pytest.fixture
def valid_event():
    return EventGenerator(42).generate_events(
        [1, 2, 3],
        [1, 2, 3],
        count=1,
    )[0]


def test_successful_quality_check():
    report = QualityReport()
    report.check("record count", 100, 100)

    assert report.passed
    assert report.summary()["passed_checks"] == 1


def test_failed_quality_check():
    report = QualityReport()
    report.check("record count", 100, 99)

    assert not report.passed
    assert report.summary()["failed_checks"] == 1


def test_quality_gate_blocks_failure():
    report = QualityReport()
    report.check("duplicates", 0, 2)

    with pytest.raises(RuntimeError):
        report.require_success()


def test_empty_report_cannot_pass():
    report = QualityReport()
    assert not report.passed


def test_valid_event_schema(valid_event):
    event = CustomerEvent.model_validate(valid_event)
    assert event.customer_id > 0


def test_missing_event_field(valid_event):
    del valid_event["customer_id"]

    with pytest.raises(ValidationError):
        CustomerEvent.model_validate(valid_event)


def test_invalid_event_type(valid_event):
    valid_event["event_type"] = "unknown"

    with pytest.raises(ValidationError):
        CustomerEvent.model_validate(valid_event)


def test_invalid_timestamp(valid_event):
    valid_event["event_timestamp"] = "invalid"

    with pytest.raises(ValidationError):
        CustomerEvent.model_validate(valid_event)


def test_invalid_product_relationship(valid_event):
    valid_event["event_type"] = "product_view"
    valid_event["product_id"] = None

    with pytest.raises(ValidationError):
        CustomerEvent.model_validate(valid_event)


def test_unsupported_schema_version(valid_event):
    valid_event["schema_version"] = 2

    with pytest.raises(ValidationError):
        CustomerEvent.model_validate(valid_event)
