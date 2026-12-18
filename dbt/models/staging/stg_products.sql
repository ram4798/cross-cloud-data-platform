SELECT
    product_id,
    TRIM(product_name) AS product_name,
    TRIM(category) AS category,
    CAST(unit_price AS {{ money_type(14) }}) AS unit_price,
    created_at,
    updated_at
FROM {{ source('bronze', 'products') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY product_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1
