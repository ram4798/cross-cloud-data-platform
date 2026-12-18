SELECT
    order_item_id,
    order_id,
    product_id,
    quantity,
    CAST(unit_price AS {{ money_type(14) }}) AS unit_price,
    CAST(
        quantity * unit_price AS {{ money_type(18) }}
    ) AS line_amount,
    created_at,
    updated_at
FROM {{ source('bronze', 'order_items') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_item_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1
