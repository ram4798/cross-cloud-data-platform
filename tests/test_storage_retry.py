"""Tests for Parquet output and retry behavior."""

from unittest.mock import Mock

import pyarrow.parquet as pq
import pytest

from cross_cloud.retry import run_with_retry
from cross_cloud.storage.parquet import write_parquet


def test_parquet_roundtrip(tmp_path):
    path = write_parquet(
        [{"order_id": 1}, {"order_id": 2}],
        tmp_path / "orders.parquet",
    )

    assert pq.read_table(path).num_rows == 2


def test_empty_batch_rejected(tmp_path):
    with pytest.raises(ValueError):
        write_parquet([], tmp_path / "empty.parquet")


def test_parquet_overwrite(tmp_path):
    path = tmp_path / "orders.parquet"

    write_parquet([{"order_id": 1}], path)
    write_parquet([{"order_id": 2}], path)

    assert pq.read_table(path).to_pylist() == [{"order_id": 2}]


def test_retry_success():
    operation = Mock(side_effect=[OSError("Transient failure"), "OK"])

    result = run_with_retry(
        operation,
        exceptions=(OSError,),
        max_retries=2,
        base_delay=0,
    )

    assert result == "OK"
    assert operation.call_count == 2


def test_retry_exhaustion():
    operation = Mock(side_effect=OSError("Unavailable"))

    with pytest.raises(OSError):
        run_with_retry(
            operation,
            exceptions=(OSError,),
            max_retries=2,
            base_delay=0,
        )

    assert operation.call_count == 3


def test_permanent_error_not_retried():
    operation = Mock(side_effect=ValueError("Invalid data"))

    with pytest.raises(ValueError):
        run_with_retry(
            operation,
            exceptions=(OSError,),
            max_retries=3,
            base_delay=0,
        )

    assert operation.call_count == 1
