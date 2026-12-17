"""Tests for offline BigQuery SQL generation."""

import pytest

from cross_cloud.warehouse.bigquery_sql import (
    generate_bronze_sql,
    generate_transform_sql,
)
from cross_cloud.warehouse.bronze import SOURCE_GROUPS


def test_bronze_external_tables():
    manifest = {
        "files": [
            {"object_name": (f"{prefix}/{'a' * 64}.parquet")}
            for prefix in SOURCE_GROUPS
        ]
    }

    sql = generate_bronze_sql(
        manifest,
        "test-project",
        "test-bucket",
    )

    assert sql.count("CREATE OR REPLACE EXTERNAL TABLE") == 6

    assert sql.count("CREATE OR REPLACE TABLE") == 6

    assert sql.count("gs://test-bucket/") == 6


def test_partitioning_and_clustering():
    sql = generate_transform_sql("test-project")

    assert "PARTITION BY order_day" in sql
    assert "PARTITION BY event_date" in sql
    assert "CLUSTER BY customer_id" in sql
    assert "`test-project.gold.fact_sales`" in sql


def test_invalid_project_rejected():
    with pytest.raises(ValueError):
        generate_transform_sql("invalid;project")


def test_incomplete_manifest_rejected():
    with pytest.raises(ValueError):
        generate_bronze_sql(
            {"files": []},
            "test-project",
            "test-bucket",
        )
