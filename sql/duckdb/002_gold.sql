CREATE SCHEMA IF NOT EXISTS gold;

CREATE OR REPLACE TABLE gold.dim_customers AS
SELECT
    customer_id,
    full_name,
    email,
    country,
    created_at
FROM silver.customers;

CREATE OR REPLACE TABLE gold.dim_products AS
SELECT
    product_id,
    product_name,
    category,
    unit_price
FROM silver.products;

CREATE OR REPLACE TABLE gold.fact_orders AS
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
FROM silver.orders o
LEFT JOIN silver.payments p
    ON o.order_id = p.order_id;

CREATE OR REPLACE TABLE gold.fact_sales AS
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
FROM silver.order_items i
JOIN gold.fact_orders o
    ON i.order_id = o.order_id;

CREATE OR REPLACE TABLE gold.daily_revenue AS
SELECT
    order_day,
    COUNT(*) AS total_orders,
    SUM(
        CASE WHEN payment_status = 'completed'
         AND order_status <> 'cancelled'
        THEN 1 ELSE 0 END
    ) AS paid_orders,
    SUM(revenue) AS total_revenue
FROM gold.fact_orders
GROUP BY order_day;

CREATE OR REPLACE TABLE gold.product_performance AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    COALESCE(SUM(s.quantity), 0) AS ordered_units,
    COUNT(DISTINCT s.order_id) AS total_orders,
    COALESCE(SUM(s.revenue), 0) AS total_revenue
FROM gold.dim_products p
LEFT JOIN gold.fact_sales s
    ON p.product_id = s.product_id
GROUP BY
    p.product_id,
    p.product_name,
    p.category;

CREATE OR REPLACE TABLE gold.customer_summary AS
SELECT
    c.customer_id,
    c.full_name,
    c.country,
    COUNT(o.order_id) AS total_orders,
    COALESCE(SUM(o.revenue), 0) AS lifetime_revenue,
    MIN(o.order_day) AS first_order_date,
    MAX(o.order_day) AS latest_order_date
FROM gold.dim_customers c
LEFT JOIN gold.fact_orders o
    ON c.customer_id = o.customer_id
GROUP BY
    c.customer_id,
    c.full_name,
    c.country;

CREATE OR REPLACE TABLE gold.conversion_funnel AS
WITH sessions AS (
    SELECT
        COUNT(DISTINCT session_id) AS total_sessions,
        COUNT(DISTINCT CASE
            WHEN event_type = 'page_view'
            THEN session_id
        END) AS page_view_sessions,
        COUNT(DISTINCT CASE
            WHEN event_type = 'product_view'
            THEN session_id
        END) AS product_view_sessions,
        COUNT(DISTINCT CASE
            WHEN event_type = 'add_to_cart'
            THEN session_id
        END) AS cart_sessions,
        COUNT(DISTINCT CASE
            WHEN event_type = 'checkout'
            THEN session_id
        END) AS checkout_sessions
    FROM silver.events
)
SELECT
    *,
    ROUND(
        100.0 * checkout_sessions
        / NULLIF(total_sessions, 0),
        2
    ) AS checkout_rate_pct
FROM sessions;
