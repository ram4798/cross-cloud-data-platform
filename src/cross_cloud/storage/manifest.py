"""Build deterministic ingestion manifests."""

import json
from pathlib import Path

import pyarrow.parquet as pq

from cross_cloud.storage.gcs import sha256_bytes


def describe_file(path, root):
    path = Path(path)
    root = Path(root)

    relative = path.relative_to(root).as_posix()
    content = path.read_bytes()
    digest = sha256_bytes(content)

    return {
        "source_path": relative,
        "object_name": f"raw/{relative}",
        "sha256": digest,
        "bytes": len(content),
        "records": pq.read_metadata(path).num_rows,
    }


def build_manifest(entries):
    entries = sorted(
        entries,
        key=lambda item: item["object_name"],
    )

    return {
        "schema_version": 1,
        "file_count": len(entries),
        "record_count": sum(item["records"] for item in entries),
        "total_bytes": sum(item["bytes"] for item in entries),
        "files": entries,
    }


def serialize_manifest(manifest):
    return json.dumps(
        manifest,
        sort_keys=True,
        indent=2,
    ).encode("utf-8")
