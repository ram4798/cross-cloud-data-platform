"""Verify full ingestion and unchanged-source reruns."""

import sqlite3
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq


def main():
    with TemporaryDirectory() as directory:
        command = [
            sys.executable,
            "scripts/run_ingestion.py",
            "--work-dir",
            directory,
        ]

        outputs = []

        for _ in range(2):
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
            )

            if result.returncode:
                print(result.stdout)
                print(result.stderr, file=sys.stderr)
                result.check_returncode()

            outputs.append(result.stdout)

        if "Total records ingested: 46200" not in outputs[0]:
            raise RuntimeError("Initial ingestion failed.")

        if "Total records ingested: 0" not in outputs[1]:
            raise RuntimeError("Incremental rerun failed.")

        files = list(Path(directory).rglob("*.parquet"))

        records = sum(pq.read_metadata(path).num_rows for path in files)

        if records != 46200 or len(files) != 57:
            raise RuntimeError("Parquet reconciliation failed.")

        state = Path(directory) / "state" / "ingestion.db"

        with sqlite3.connect(state) as db:
            watermarks = db.execute("SELECT COUNT(*) FROM watermarks").fetchone()[0]

            objects = db.execute("SELECT COUNT(*) FROM processed_objects").fetchone()[0]

            runs = db.execute(
                "SELECT COUNT(*) FROM ingestion_runs WHERE status = 'SUCCESS'"
            ).fetchone()[0]

        assert watermarks == 5
        assert objects == 30
        assert runs == 12

        print("[PASS] Initial ingestion: 46200")
        print("[PASS] Incremental rerun: 0")
        print("[PASS] Parquet files: 57")
        print("[PASS] PostgreSQL watermarks: 5")
        print("[PASS] Processed S3 objects: 30")
        print("[PASS] Successful audit records: 12")


if __name__ == "__main__":
    main()
