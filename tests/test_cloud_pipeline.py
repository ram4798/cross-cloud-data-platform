import importlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.fixture
def runner(monkeypatch):
    scripts = Path(__file__).resolve().parents[1] / "scripts"

    monkeypatch.syspath_prepend(str(scripts))

    return importlib.import_module("run_cloud_pipeline")


def test_dry_run_does_not_access_cloud(runner, monkeypatch):
    load_settings = Mock()

    monkeypatch.setattr(runner, "load_cloud_settings", load_settings)

    runner.main([])

    load_settings.assert_not_called()


def test_execution_requires_work_directory(runner):
    with pytest.raises(SystemExit):
        runner.main(["--execute"])


def test_cloud_rejects_local_work_directory(runner):
    with pytest.raises(ValueError):
        runner.validate_work_directory(runner.ROOT / "data" / "ingestion")


def test_cloud_pipeline_orchestration(runner, monkeypatch, tmp_path):
    settings = SimpleNamespace(log_level="INFO")

    destination = Mock()

    monkeypatch.setattr(runner, "configure_logging", Mock())

    monkeypatch.setattr(runner, "GCSStorage", Mock(return_value=destination))

    monkeypatch.setattr(runner, "StateStore", Mock())

    monkeypatch.setattr(runner, "ingest_postgres", Mock(return_value=10))

    monkeypatch.setattr(runner, "ingest_s3", Mock(return_value=20))

    monkeypatch.setattr(
        runner,
        "transfer_files",
        Mock(return_value={"manifest": "manifest.json"}),
    )

    monkeypatch.setattr(
        runner,
        "load_bigquery",
        Mock(return_value={"records": 30}),
    )

    monkeypatch.setattr(runner, "run_dbt", Mock())

    result = runner.execute_pipeline(settings, tmp_path)

    assert result["status"] == "success"
    assert result["new_records"] == 30
    assert result["warehouse"]["records"] == 30

    destination.ensure_bucket.assert_called_once()

    runner.load_bigquery.assert_called_once_with(
        destination,
        "manifest.json",
        settings,
    )

    runner.run_dbt.assert_called_once_with(settings)
