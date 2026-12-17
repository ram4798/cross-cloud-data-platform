# BigQuery Deployment

Generate environment-specific SQL with:

    python scripts/generate_bigquery_sql.py \
        --manifest <manifest-path> \
        --project <gcp-project> \
        --bucket <gcs-bucket>

Generated files are written to data/bigquery/.

These SQL files are deployment candidates and must be
validated in a real BigQuery environment before use.
