SELECT
    c.customer_id,
    c.full_name,
    c.country,
    COUNT(o.order_id) AS total_orders,
    COALESCE(SUM(o.revenue), 0) AS lifetime_revenue,
    MIN(o.order_day) AS first_order_date,
    MAX(o.order_day) AS latest_order_date
FROM {{ ref('dim_customers') }} c
LEFT JOIN {{ ref('fact_orders') }} o
    ON c.customer_id = o.customer_id
GROUP BY
    c.customer_id,
    c.full_name,
    c.country
