from unittest.mock import patch

import pytest

from cross_cloud.extractors.s3 import S3Extractor
from cross_cloud.settings import CloudSettings, load_cloud_settings
from cross_cloud.storage.gcs import GCSStorage


def cloud_config():
    return {
        "postgres_host": "database.example.internal",
        "postgres_port": 5432,
        "postgres_db": "ecommerce",
        "postgres_user": "reader",
        "postgres_password": "mock_password",
        "postgres_sslrootcert": "/example/rds-ca.pem",
        "aws_default_region": "us-east-1",
        "aws_s3_bucket": "example-source-bucket",
        "gcp_project_id": "example-test-project",
        "gcs_bucket": "example-raw-bucket",
        "bigquery_project_id": "example-test-project",
        "bigquery_raw_dataset": "bronze",
        "bigquery_staging_dataset": "silver",
        "bigquery_analytics_dataset": "gold",
    }


def test_cloud_configuration():
    settings = CloudSettings(**cloud_config())

    assert settings.app_env == "cloud"
    assert settings.postgres_sslmode == "verify-full"
    assert settings.aws_endpoint_url is None
    assert settings.storage_emulator_host is None


@pytest.mark.parametrize(
    "override",
    [
        {"postgres_host": "localhost"},
        {"aws_endpoint_url": "http://127.0.0.1:15000"},
        {"storage_emulator_host": "http://localhost:4443"},
        {"postgres_sslmode": "disable"},
        {"postgres_sslrootcert": ""},
        {"gcp_project_id": "cross-cloud-local"},
        {"aws_access_key_id": "test"},
        {"postgres_password": "local_dev_password"},
    ],
)
def test_cloud_rejects_unsafe_configuration(override):
    with pytest.raises(ValueError):
        CloudSettings(**{**cloud_config(), **override})


def test_cloud_mode_requires_explicit_opt_in(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")

    with pytest.raises(ValueError):
        load_cloud_settings()


@patch("cross_cloud.extractors.s3.boto3.client")
def test_s3_uses_default_credential_chain(client):
    settings = CloudSettings(**cloud_config())

    S3Extractor(settings)

    args, kwargs = client.call_args

    assert args == ("s3",)
    assert kwargs["region_name"] == "us-east-1"
    assert "aws_access_key_id" not in kwargs
    assert "aws_secret_access_key" not in kwargs
    assert "endpoint_url" not in kwargs
    assert kwargs["config"].ignore_configured_endpoint_urls


@patch("cross_cloud.storage.gcs.storage.Client")
def test_gcs_uses_adc(client, monkeypatch):
    monkeypatch.delenv(
        "STORAGE_EMULATOR_HOST",
        raising=False,
    )

    settings = CloudSettings(**cloud_config())

    GCSStorage(settings)

    client.assert_called_once_with(project=settings.gcp_project_id)


@patch("cross_cloud.storage.gcs.storage.Client")
def test_cloud_bucket_is_not_created(client, monkeypatch):
    monkeypatch.delenv(
        "STORAGE_EMULATOR_HOST",
        raising=False,
    )

    settings = CloudSettings(**cloud_config())
    storage = GCSStorage(settings)

    storage.bucket.exists.return_value = False

    with pytest.raises(FileNotFoundError):
        storage.ensure_bucket()

    client.return_value.create_bucket.assert_not_called()


@patch("cross_cloud.extractors.postgres.psycopg.connect")
def test_cloud_postgres_requires_tls(connect):
    from cross_cloud.extractors.postgres import PostgresExtractor

    settings = CloudSettings(**cloud_config())

    PostgresExtractor(settings).connect()

    kwargs = connect.call_args.kwargs

    assert kwargs["sslmode"] == "verify-full"
    assert kwargs["sslrootcert"] == "/example/rds-ca.pem"
    assert kwargs["connect_timeout"] == 5
