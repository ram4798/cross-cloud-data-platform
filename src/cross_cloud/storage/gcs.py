"""Google Cloud Storage upload and verification."""

import hashlib
import os

from google.api_core.client_options import ClientOptions
from google.api_core.exceptions import (
    Conflict,
    PreconditionFailed,
)
from google.auth.credentials import AnonymousCredentials
from google.cloud import storage


def sha256_bytes(content):
    return hashlib.sha256(content).hexdigest()


class GCSStorage:
    def __init__(self, settings, bucket_name=None):
        self.cloud_mode = settings.app_env == "cloud"

        if self.cloud_mode:
            if settings.storage_emulator_host or os.environ.get(
                "STORAGE_EMULATOR_HOST"
            ):
                raise ValueError("Cloud GCS cannot use an emulator.")

            self.client = storage.Client(
                project=settings.gcp_project_id,
            )

            self.bucket = self.client.bucket(bucket_name or settings.gcs_bucket)

            return

        if settings.app_env != "local":
            raise ValueError("Local emulator required.")

        if settings.storage_emulator_host not in {
            "http://localhost:4443",
            "http://127.0.0.1:4443",
        }:
            raise ValueError("Unsafe GCS endpoint.")

        self.client = storage.Client(
            project=settings.gcp_project_id,
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(api_endpoint=settings.storage_emulator_host),
        )

        self.bucket = self.client.bucket(bucket_name or settings.gcs_bucket)

    def ensure_bucket(self):
        if not self.bucket.exists():
            if self.cloud_mode:
                raise FileNotFoundError(
                    f"Cloud bucket must be provisioned: {self.bucket.name}"
                )

            try:
                self.client.create_bucket(self.bucket)
            except Conflict:
                pass

        return self.bucket.name

    def upload_verified(self, name, content, content_type):
        digest = sha256_bytes(content)
        blob = self.bucket.blob(name)
        uploaded = False

        if not blob.exists():
            blob.metadata = {"sha256": digest}

            try:
                blob.upload_from_string(
                    content,
                    content_type=content_type,
                    if_generation_match=0,
                )

                uploaded = True

            except PreconditionFailed:
                pass

        downloaded = blob.download_as_bytes()

        if sha256_bytes(downloaded) != digest:
            raise RuntimeError(f"Destination checksum mismatch: {name}")

        return {
            "object_name": name,
            "sha256": digest,
            "bytes": len(content),
            "uploaded": uploaded,
        }

    def list_objects(self, prefix=""):
        return list(self.client.list_blobs(self.bucket, prefix=prefix))
