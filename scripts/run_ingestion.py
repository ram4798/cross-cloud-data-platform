"""Execute local PostgreSQL and S3 ingestion."""

import argparse
import hashlib
from pathlib import Path
from uuid import uuid4

from cross_cloud.extractors.metadata import SOURCE_TABLES
from cross_cloud.extractors.postgres import PostgresExtractor
from cross_cloud.extractors.s3 import S3Extractor
from cross_cloud.logging_utils import configure_logging
from cross_cloud.retry import run_with_retry
from cross_cloud.settings import load_settings
from cross_cloud.state.store import StateStore
from cross_cloud.storage.parquet import write_parquet


def persist(records, path, settings):
    return run_with_retry(
        lambda: write_parquet(records, path),
        exceptions=(OSError,),
        max_retries=settings.ingestion_max_retries,
    )


def ingest_postgres(settings, store, root):
    extractor = PostgresExtractor(settings)
    total = 0

    for table in SOURCE_TABLES:
        run_id = str(uuid4())
        source = f"postgresql:{table}"
        count = 0

        store.start_run(run_id, source)

        try:
            watermark = store.get_watermark(source)

            for batch in extractor.extract(table, watermark, run_id):
                identity = hashlib.sha256(
                    str(batch.watermark.as_dict()).encode()
                ).hexdigest()

                destination = root / "postgresql" / table / f"{identity}.parquet"

                persist(batch.records, destination, settings)

                store.save_watermark(source, batch.watermark)

                count += batch.record_count

            store.finish_run(run_id, "SUCCESS", count)

            total += count

            print(f"{table}: {count} records ingested")

        except Exception as error:
            store.finish_run(
                run_id,
                "FAILED",
                count,
                type(error).__name__,
            )
            raise

    return total


def ingest_s3(settings, store, root):
    extractor = S3Extractor(settings)

    run_id = str(uuid4())
    total = 0
    skipped = 0

    store.start_run(run_id, "s3")

    try:
        for obj in extractor.discover():
            if store.object_processed(obj.key, obj.etag):
                skipped += 1
                continue

            records = extractor.extract(obj)

            identity = hashlib.sha256(f"{obj.key}:{obj.etag}".encode()).hexdigest()

            destination = root / "s3" / "events" / f"{identity}.parquet"

            if records:
                persist(records, destination, settings)

            store.mark_object_processed(obj.key, obj.etag)

            total += len(records)

        store.finish_run(run_id, "SUCCESS", total)

        print("S3 records ingested:", total)
        print("S3 objects skipped:", skipped)

    except Exception as error:
        store.finish_run(
            run_id,
            "FAILED",
            total,
            type(error).__name__,
        )
        raise

    return total


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--source",
        choices=["postgresql", "s3", "all"],
        default="all",
    )

    parser.add_argument(
        "--work-dir",
        default="data/ingestion",
    )

    args = parser.parse_args()

    settings = load_settings()
    configure_logging(settings.log_level)

    work_dir = Path(args.work_dir)
    root = work_dir / "raw"

    store = StateStore(work_dir / "state" / "ingestion.db")

    total = 0

    if args.source in {"postgresql", "all"}:
        total += ingest_postgres(settings, store, root)

    if args.source in {"s3", "all"}:
        total += ingest_s3(settings, store, root)

    print("Total records ingested:", total)


if __name__ == "__main__":
    main()
