# Synthetic Operational Data

## Overview

The project generates reproducible synthetic e-commerce
data using Python, Faker and seeded random generation.

No real customer information is used.

## Initial Dataset

| Table | Record Count |
|---|---:|
| customers | 1000 |
| products | 200 |
| orders | 5000 |
| order_items | 15000 |
| payments | 5000 |
| Total | 26200 |

## Design

- Random seed: 42
- Three distinct products per order
- Random quantities and product prices
- Synthetic customer names and reserved example.com emails
- Five order statuses
- Four payment methods
- Decimal arithmetic for monetary calculations
- Referential integrity enforced by PostgreSQL

## Execution

    make init-db
    make seed-db

## Idempotency

Existing primary keys are skipped using
ON CONFLICT DO NOTHING.

Database loading runs inside a transaction.

Identity sequences are synchronized after loading
explicit primary key values.

## Testing

Unit tests validate dataset counts, reproducibility,
foreign key relationships, unique customer emails
and payment amount calculations.

## Limitations

The initial generator creates a fixed baseline dataset.
Reruns do not update existing records.

Incremental inserts and updates will be introduced
during ingestion framework development.

The data is synthetic and is not intended to represent
actual business performance.
