SELECT
    order_day,
    COUNT(*) AS total_orders,
    SUM(
        CASE WHEN payment_status = 'completed'
         AND order_status <> 'cancelled'
        THEN 1 ELSE 0 END
    ) AS paid_orders,
    SUM(revenue) AS total_revenue
FROM {{ ref('fact_orders') }}
GROUP BY order_day
