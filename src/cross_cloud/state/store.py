"""Durable local ingestion checkpoints and audit records."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from cross_cloud.extractors.models import Watermark


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class StateStore:
    def __init__(
        self,
        path="data/state/ingestion.db",
    ):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS watermarks (
                    source TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    primary_key INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS processed_objects (
                    object_key TEXT PRIMARY KEY,
                    etag TEXT NOT NULL,
                    processed_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ingestion_runs (
                    run_id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    status TEXT NOT NULL,
                    records INTEGER DEFAULT 0,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    error TEXT
                );
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)

        try:
            with db:
                yield db
        finally:
            db.close()

    def get_watermark(self, source):
        with self.connect() as db:
            row = db.execute(
                """
                SELECT timestamp, primary_key
                FROM watermarks
                WHERE source = ?
                """,
                (source,),
            ).fetchone()

        if row is None:
            return None

        return Watermark(
            datetime.fromisoformat(row[0]),
            row[1],
        )

    def save_watermark(self, source, watermark):
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO watermarks
                    (source, timestamp, primary_key)
                VALUES (?, ?, ?)
                ON CONFLICT(source) DO UPDATE SET
                    timestamp = excluded.timestamp,
                    primary_key = excluded.primary_key
                """,
                (
                    source,
                    watermark.timestamp.astimezone(timezone.utc).isoformat(),
                    watermark.primary_key,
                ),
            )

    def object_processed(self, key, etag):
        with self.connect() as db:
            row = db.execute(
                """
                SELECT 1 FROM processed_objects
                WHERE object_key = ? AND etag = ?
                """,
                (key, etag),
            ).fetchone()

        return row is not None

    def mark_object_processed(self, key, etag):
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO processed_objects
                    (object_key, etag, processed_at)
                VALUES (?, ?, ?)
                ON CONFLICT(object_key) DO UPDATE SET
                    etag = excluded.etag,
                    processed_at = excluded.processed_at
                """,
                (key, etag, utc_now()),
            )

    def start_run(self, run_id, source):
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO ingestion_runs
                    (run_id, source, status, started_at)
                VALUES (?, ?, 'RUNNING', ?)
                """,
                (run_id, source, utc_now()),
            )

    def finish_run(self, run_id, status, records, error=None):
        if status not in {"SUCCESS", "FAILED"}:
            raise ValueError("Invalid terminal status.")

        with self.connect() as db:
            db.execute(
                """
                UPDATE ingestion_runs
                SET status = ?, records = ?,
                    finished_at = ?, error = ?
                WHERE run_id = ?
                """,
                (
                    status,
                    records,
                    utc_now(),
                    error,
                    run_id,
                ),
            )
