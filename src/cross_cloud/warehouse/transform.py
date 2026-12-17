"""Execute transactional warehouse transformations."""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[3]

SQL_FILES = [
    ROOT / "sql/duckdb/001_silver.sql",
    ROOT / "sql/duckdb/002_gold.sql",
]


def transform_warehouse(database):
    database = Path(database)

    if not database.is_file():
        raise FileNotFoundError(database)

    with duckdb.connect(str(database)) as db:
        db.execute("SET TimeZone = 'UTC'")
        db.execute("BEGIN TRANSACTION")

        try:
            for path in SQL_FILES:
                db.execute(path.read_text())

            db.execute("COMMIT")

        except Exception:
            db.execute("ROLLBACK")
            raise

        tables = db.execute("""
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema IN ('silver', 'gold')
            ORDER BY table_schema, table_name
        """).fetchall()

        results = {}

        for schema, table in tables:
            count = db.execute(f'SELECT COUNT(*) FROM "{schema}"."{table}"').fetchone()[
                0
            ]

            results[f"{schema}.{table}"] = count

    return results
