"""Tests for centralized ingestion configuration."""

import pytest
from pydantic import ValidationError

from cross_cloud.settings import Settings, load_settings


def test_load_example_configuration():
    settings = load_settings(".env.example")

    assert settings.app_env == "local"
    assert settings.ingestion_batch_size > 0


def test_environment_precedence(monkeypatch):
    monkeypatch.setenv("INGESTION_BATCH_SIZE", "250")

    settings = load_settings(".env.example")

    assert settings.ingestion_batch_size == 250


def test_invalid_batch_size():
    values = load_settings(".env.example").model_dump()
    values["ingestion_batch_size"] = 0

    with pytest.raises(ValidationError):
        Settings.model_validate(values)


def test_invalid_postgres_port():
    values = load_settings(".env.example").model_dump()
    values["postgres_port"] = 99999

    with pytest.raises(ValidationError):
        Settings.model_validate(values)


def test_remote_endpoint_rejected():
    values = load_settings(".env.example").model_dump()
    values["aws_endpoint_url"] = "https://s3.amazonaws.com"

    with pytest.raises(ValidationError):
        Settings.model_validate(values)


def test_password_masking():
    settings = load_settings(".env.example")

    assert settings.postgres_password.get_secret_value()
    assert str(settings.postgres_password) == "**********"
