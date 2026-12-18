"""Full and incremental PostgreSQL extraction."""

from time import perf_counter
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from cross_cloud.extractors.metadata import get_table_config
from cross_cloud.extractors.models import ExtractionBatch, Watermark
from cross_cloud.logging_utils import get_logger

logger = get_logger("extractors.postgres")


class PostgresExtractor:
    """Extract operational records using keyset pagination."""

    def __init__(self, settings):
        self.settings = settings

    def connect(self):
        tls_options = {}

        if getattr(self.settings, "app_env", "local") == "cloud":
            tls_options = {
                "sslmode": "verify-full",
                "sslrootcert": self.settings.postgres_sslrootcert,
            }

        return psycopg.connect(
            host=self.settings.postgres_host,
            port=self.settings.postgres_port,
            dbname=self.settings.postgres_db,
            user=self.settings.postgres_user,
            password=(self.settings.postgres_password.get_secret_value()),
            connect_timeout=5,
            row_factory=dict_row,
            **tls_options,
        )

    def build_query(self, table, watermark=None):
        config = get_table_config(table)

        query = sql.SQL("SELECT * FROM {}.{}").format(
            sql.Identifier(config.schema),
            sql.Identifier(config.name),
        )

        parameters = []

        if watermark is not None:
            query += sql.SQL(" WHERE ({}, {}) > (%s, %s)").format(
                sql.Identifier(config.watermark_column),
                sql.Identifier(config.primary_key),
            )

            parameters.extend(
                [
                    watermark.timestamp,
                    watermark.primary_key,
                ]
            )

        query += sql.SQL(" ORDER BY {}, {} LIMIT %s").format(
            sql.Identifier(config.watermark_column),
            sql.Identifier(config.primary_key),
        )

        parameters.append(self.settings.ingestion_batch_size)

        return query, parameters

    def extract(self, table, watermark=None, run_id=None):
        config = get_table_config(table)

        run_id = run_id or str(uuid4())
        start = perf_counter()

        batch_number = 0
        total_records = 0
        current_watermark = watermark

        logger.info(
            "PostgreSQL extraction started",
            extra={
                "run_id": run_id,
                "source": "postgresql",
                "table": table,
                "status": "running",
            },
        )

        with self.connect() as connection:
            connection.execute(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
            )

            while True:
                query, parameters = self.build_query(table, current_watermark)

                with connection.cursor() as cursor:
                    cursor.execute(query, parameters)
                    records = cursor.fetchall()

                if not records:
                    break

                batch_number += 1
                total_records += len(records)

                last_record = records[-1]

                current_watermark = Watermark(
                    timestamp=last_record[config.watermark_column],
                    primary_key=last_record[config.primary_key],
                )

                logger.info(
                    f"Extraction batch {batch_number} completed",
                    extra={
                        "run_id": run_id,
                        "source": "postgresql",
                        "table": table,
                        "records": len(records),
                    },
                )

                yield ExtractionBatch(
                    table=table,
                    batch_number=batch_number,
                    records=records,
                    watermark=current_watermark,
                )

        logger.info(
            "PostgreSQL extraction completed",
            extra={
                "run_id": run_id,
                "source": "postgresql",
                "table": table,
                "records": total_records,
                "duration_seconds": round(perf_counter() - start, 3),
                "status": "success",
            },
        )
