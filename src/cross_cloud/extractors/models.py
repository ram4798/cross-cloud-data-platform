"""Shared ingestion data models."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, order=True)
class Watermark:
    timestamp: datetime
    primary_key: int

    def __post_init__(self):
        if self.timestamp.utcoffset() is None:
            raise ValueError("Timezone-aware timestamp required.")

        if self.primary_key < 0:
            raise ValueError("Primary key cannot be negative.")

    def as_dict(self):
        return {
            "timestamp": self.timestamp.isoformat(),
            "primary_key": self.primary_key,
        }


@dataclass
class ExtractionBatch:
    table: str
    batch_number: int
    records: list[dict]
    watermark: Watermark

    @property
    def record_count(self):
        return len(self.records)
