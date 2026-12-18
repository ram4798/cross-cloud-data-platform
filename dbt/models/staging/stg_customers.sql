SELECT
    customer_id,
    TRIM(full_name) AS full_name,
    LOWER(TRIM(email)) AS email,
    TRIM(country) AS country,
    created_at,
    updated_at
FROM {{ source('bronze', 'customers') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY customer_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1
