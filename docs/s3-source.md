# Amazon S3 Source Data

## Overview

Customer activity events are stored in Amazon S3.
Local development uses the Moto S3 emulator.

## Dataset

- 20,000 synthetic customer activity events
- 30 daily partitions
- JSON Lines format
- UTC timestamps
- Unique deterministic event identifiers
- Schema version metadata

## Event Types

- page_view
- product_view
- add_to_cart
- checkout

Events are grouped into simplified customer sessions.

Customer and product identifiers are obtained from
the PostgreSQL operational database.

## Storage Layout

    ecommerce-source/
      events/
        event_date=2026-06-01/
          events.jsonl

## Execution

    make init-db
    make seed-db
    make seed-s3

## Idempotency

With unchanged source IDs and the same random seed,
the generator produces deterministic event records.

Repeated uploads overwrite the same object keys.

## Limitations

The dataset represents synthetic browsing activity.
Checkout events are not directly linked to actual
order records.

Moto stores its simulated S3 state in memory.
Data may be lost when the emulator restarts.
Run make seed-s3 to restore the baseline dataset.

Actual AWS S3 deployment and IAM policies have
not yet been validated.
