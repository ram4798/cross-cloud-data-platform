SELECT
    payment_id,
    order_id,
    CAST(amount AS {{ money_type(14) }}) AS amount,
    UPPER(TRIM(currency)) AS currency,
    LOWER(TRIM(payment_method)) AS payment_method,
    LOWER(TRIM(payment_status)) AS payment_status,
    created_at,
    updated_at
FROM {{ source('bronze', 'payments') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY payment_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1
