SELECT
    p.product_id,
    p.product_name,
    p.category,
    COALESCE(SUM(s.quantity), 0) AS ordered_units,
    COUNT(DISTINCT s.order_id) AS total_orders,
    COALESCE(SUM(s.revenue), 0) AS total_revenue
FROM {{ ref('dim_products') }} p
LEFT JOIN {{ ref('fact_sales') }} s
    ON p.product_id = s.product_id
GROUP BY
    p.product_id,
    p.product_name,
    p.category
