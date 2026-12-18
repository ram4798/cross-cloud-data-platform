SELECT
    order_id,
    customer_id,
    order_date,
    {{ utc_date('order_date') }} AS order_day,
    LOWER(TRIM(order_status)) AS order_status,
    created_at,
    updated_at
FROM {{ source('bronze', 'orders') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1
