WITH orders AS (
    SELECT COALESCE(SUM(revenue), 0) AS total
    FROM {{ ref('fact_orders') }}
),

daily AS (
    SELECT COALESCE(SUM(total_revenue), 0) AS total
    FROM {{ ref('daily_revenue') }}
)

SELECT orders.total AS order_revenue,
       daily.total AS daily_revenue
FROM orders
CROSS JOIN daily
WHERE ABS(orders.total - daily.total) > 0.01
