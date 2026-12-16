# Operational Source Database

## Overview

PostgreSQL simulates the AWS RDS operational database
for an e-commerce business.

## Schema

The ecommerce schema contains five normalized tables:

| Table | Grain |
|---|---|
| customers | One row per customer |
| products | One row per product |
| orders | One row per order |
| order_items | One row per order line |
| payments | One payment record per order |

## Data Integrity

- Primary keys uniquely identify source records.
- Foreign keys enforce referential integrity.
- Check constraints enforce valid business values.
- Unique constraints prevent duplicate customer emails
  and multiple payment records per order.
- Numeric types preserve monetary precision.

## Incremental Ingestion

All source tables contain created_at and updated_at
timestamps.

Database triggers automatically update updated_at
when a source record changes.

Composite indexes on updated_at and primary keys
support ordered incremental extraction.

Overlapping extraction windows and destination
deduplication will handle late-committing transactions.

## Initialization

Run:

    make init-db

The schema initialization scripts are rerunnable.

## Limitations

This is a simplified operational data model.

Multiple payment attempts, partial payments, physical
record deletion tracking and production migration
management are outside the initial implementation.

The database currently runs locally in Docker.
AWS RDS deployment has not yet been validated.
