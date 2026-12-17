"""Upload local Parquet staging files to GCS."""

import argparse
import json
from pathlib import Path

from cross_cloud.settings import load_settings
from cross_cloud.storage.gcs import (
    GCSStorage,
    sha256_bytes,
)
from cross_cloud.storage.manifest import (
    build_manifest,
    describe_file,
    serialize_manifest,
)


def transfer_files(root, destination):
    root = Path(root)

    files = sorted(root.rglob("*.parquet"))

    if not files:
        raise RuntimeError(f"No Parquet files available in {root}")

    destination.ensure_bucket()

    entries = []
    uploaded = 0
    skipped = 0

    for path in files:
        entry = describe_file(path, root)

        result = destination.upload_verified(
            entry["object_name"],
            path.read_bytes(),
            "application/octet-stream",
        )

        if result["sha256"] != entry["sha256"]:
            raise RuntimeError("File changed during transfer.")

        if result["uploaded"]:
            uploaded += 1
        else:
            skipped += 1

        entries.append(entry)

    manifest = build_manifest(entries)
    content = serialize_manifest(manifest)

    manifest_id = sha256_bytes(content)

    manifest_name = f"manifests/{manifest_id}.json"

    destination.upload_verified(
        manifest_name,
        content,
        "application/json",
    )

    return {
        "bucket": destination.bucket.name,
        "uploaded": uploaded,
        "skipped": skipped,
        "files": manifest["file_count"],
        "records": manifest["record_count"],
        "bytes": manifest["total_bytes"],
        "manifest": manifest_name,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default="data/ingestion/raw",
    )

    parser.add_argument("--bucket")

    args = parser.parse_args()

    destination = GCSStorage(
        load_settings(),
        bucket_name=args.bucket,
    )

    result = transfer_files(
        args.input,
        destination,
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
