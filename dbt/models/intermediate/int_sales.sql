SELECT
    i.order_item_id,
    i.order_id,
    i.product_id,
    o.customer_id,
    o.order_day,
    o.order_status,
    o.payment_status,
    i.quantity,
    i.unit_price,
    i.line_amount,
    CASE
        WHEN o.payment_status = 'completed'
         AND o.order_status <> 'cancelled'
        THEN i.line_amount
        ELSE 0
    END AS revenue
FROM {{ ref('stg_order_items') }} i
JOIN {{ ref('int_orders') }} o
    ON i.order_id = o.order_id
