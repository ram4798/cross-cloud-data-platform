SELECT
    event_id,
    customer_id,
    product_id,
    session_id,
    LOWER(TRIM(event_type)) AS event_type,
    event_timestamp,
    {{ utc_date('event_timestamp') }} AS event_date,
    device_type,
    traffic_source,
    schema_version
FROM {{ source('bronze', 'events') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY event_id
    ORDER BY event_timestamp DESC, _source_object DESC
) = 1
