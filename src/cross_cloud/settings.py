"""Centralized configuration for the ingestion platform."""

import os
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import BaseModel, Field, SecretStr, model_validator


class Settings(BaseModel):
    app_env: Literal["local"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    postgres_host: str
    postgres_port: int = Field(gt=0, le=65535)
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr

    aws_access_key_id: SecretStr
    aws_secret_access_key: SecretStr
    aws_default_region: str
    aws_endpoint_url: str
    aws_s3_bucket: str

    gcp_project_id: str
    storage_emulator_host: str
    gcs_bucket: str

    bigquery_project_id: str
    bigquery_raw_dataset: str
    bigquery_staging_dataset: str
    bigquery_analytics_dataset: str

    ingestion_batch_size: int = Field(default=1000, gt=0)
    ingestion_max_retries: int = Field(default=3, ge=0)
    ingestion_overlap_minutes: int = Field(default=5, ge=0)

    @model_validator(mode="after")
    def validate_local_endpoints(self):
        if self.postgres_host not in {"localhost", "127.0.0.1"}:
            raise ValueError("Local PostgreSQL endpoint required.")

        if self.aws_endpoint_url != "http://127.0.0.1:15000":
            raise ValueError("Local S3 emulator required.")

        if self.storage_emulator_host not in {
            "http://localhost:4443",
            "http://127.0.0.1:4443",
        }:
            raise ValueError("Local GCS emulator required.")

        return self


def load_settings(env_file=".env"):
    """Load settings with environment variable precedence."""

    values = {
        **dotenv_values(Path(env_file)),
        **os.environ,
    }

    config = {
        field: values[field.upper()]
        for field in Settings.model_fields
        if values.get(field.upper()) is not None
    }

    return Settings.model_validate(config)
