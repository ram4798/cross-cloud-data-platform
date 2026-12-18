SELECT
    o.order_id,
    o.customer_id,
    o.order_day,
    o.order_status,
    p.payment_status,
    p.payment_method,
    p.currency,
    p.amount AS order_amount,
    CASE
        WHEN p.payment_status = 'completed'
         AND o.order_status <> 'cancelled'
        THEN p.amount
        ELSE 0
    END AS revenue
FROM {{ ref('stg_orders') }} o
LEFT JOIN {{ ref('stg_payments') }} p
    ON o.order_id = p.order_id
