"""Atomic local Parquet serialization."""

import os
from pathlib import Path
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq


def write_parquet(records, destination):
    if not records:
        raise ValueError("Cannot write an empty batch.")

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    normalized = [
        {
            key: str(value)
            if key in {"event_id", "session_id"} and value is not None
            else value
            for key, value in record.items()
        }
        for record in records
    ]

    table = pa.Table.from_pylist(normalized)

    for name in table.column_names:
        target_type = None

        if name in {"unit_price", "amount"}:
            target_type = pa.decimal128(14, 2)
        elif name.endswith("_id") and name not in {"event_id", "session_id"}:
            target_type = pa.int64()

        if target_type is not None:
            index = table.schema.get_field_index(name)

            table = table.set_column(
                index,
                name,
                table[name].cast(target_type),
            )

    temporary = destination.with_name(f".{destination.name}.{uuid4().hex}.tmp")

    try:
        pq.write_table(
            table,
            temporary,
            compression="snappy",
        )

        os.replace(temporary, destination)

    finally:
        temporary.unlink(missing_ok=True)

    return destination
