SELECT
    customer_id,
    full_name,
    email,
    country,
    created_at
FROM {{ ref('stg_customers') }}
