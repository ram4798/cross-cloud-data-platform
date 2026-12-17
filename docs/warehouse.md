# Analytical Warehouse

## Architecture

The warehouse uses a Bronze, Silver and Gold design.

DuckDB provides local analytical execution.
BigQuery deployment SQL is generated separately.

## Bronze

- Six source data tables
- Manifest-driven ingestion
- SHA-256 checksum validation
- Source lineage tracking
- Transactional snapshot replacement
- Load history

## Silver

- Primary key deduplication
- Latest-record selection
- Data standardization
- Decimal data types
- Referential integrity checks

## Gold

- Customer and product dimensions
- Order-level and item-level facts
- Daily revenue
- Product performance
- Customer lifetime revenue
- Session conversion funnel

Revenue is defined as completed payments for
non-cancelled orders in the synthetic USD dataset.
Checkout events do not represent confirmed purchases.

## BigQuery Design

Deployment SQL is generated using verified manifests.

External tables reference GCS Parquet objects.
Native tables support date partitioning and clustering.

## Testing

    make check
    make check-warehouse

## Limitations

DuckDB is not a BigQuery emulator.

The generated GoogleSQL has not been executed against
a managed BigQuery environment.

The warehouse currently rebuilds complete tables.
Incremental warehouse MERGE processing is not implemented.

Production schema compatibility, IAM, regional settings,
query costs and deployment require further validation.

The generated deployment assumes a US BigQuery location
and a compatible GCS bucket location.
