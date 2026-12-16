"""Tests for structured logging."""

import json
import logging

from cross_cloud.logging_utils import (
    JsonFormatter,
    configure_logging,
    get_logger,
)


def test_json_log_format():
    record = logging.LogRecord(
        name="cross_cloud.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Test message",
        args=(),
        exc_info=None,
    )

    result = json.loads(JsonFormatter().format(record))

    assert result["message"] == "Test message"
    assert result["level"] == "INFO"
    assert "timestamp" in result


def test_structured_log_fields(capsys):
    configure_logging("INFO")
    logger = get_logger("test")

    logger.info(
        "Completed",
        extra={"records": 100, "run_id": "test-001"},
    )

    result = json.loads(capsys.readouterr().err)

    assert result["records"] == 100
    assert result["run_id"] == "test-001"


def test_duplicate_handler_prevention():
    configure_logging()
    logger = configure_logging()

    assert len(logger.handlers) == 1
