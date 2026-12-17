CREATE SCHEMA IF NOT EXISTS silver;

CREATE OR REPLACE TABLE silver.customers AS
SELECT
    customer_id,
    TRIM(full_name) AS full_name,
    LOWER(TRIM(email)) AS email,
    TRIM(country) AS country,
    created_at,
    updated_at
FROM bronze.customers
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY customer_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1;

CREATE OR REPLACE TABLE silver.products AS
SELECT
    product_id,
    TRIM(product_name) AS product_name,
    TRIM(category) AS category,
    CAST(unit_price AS DECIMAL(14, 2)) AS unit_price,
    created_at,
    updated_at
FROM bronze.products
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY product_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1;

CREATE OR REPLACE TABLE silver.orders AS
SELECT
    order_id,
    customer_id,
    order_date,
    CAST(order_date AS DATE) AS order_day,
    LOWER(TRIM(order_status)) AS order_status,
    created_at,
    updated_at
FROM bronze.orders
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1;

CREATE OR REPLACE TABLE silver.order_items AS
SELECT
    order_item_id,
    order_id,
    product_id,
    quantity,
    CAST(unit_price AS DECIMAL(14, 2)) AS unit_price,
    CAST(
        quantity * unit_price AS DECIMAL(18, 2)
    ) AS line_amount,
    created_at,
    updated_at
FROM bronze.order_items
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_item_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1;

CREATE OR REPLACE TABLE silver.payments AS
SELECT
    payment_id,
    order_id,
    CAST(amount AS DECIMAL(14, 2)) AS amount,
    UPPER(TRIM(currency)) AS currency,
    LOWER(TRIM(payment_method)) AS payment_method,
    LOWER(TRIM(payment_status)) AS payment_status,
    created_at,
    updated_at
FROM bronze.payments
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY payment_id
    ORDER BY updated_at DESC, _source_object DESC
) = 1;

CREATE OR REPLACE TABLE silver.events AS
SELECT
    event_id,
    customer_id,
    product_id,
    session_id,
    LOWER(TRIM(event_type)) AS event_type,
    event_timestamp,
    CAST(event_timestamp AS DATE) AS event_date,
    device_type,
    traffic_source,
    schema_version
FROM bronze.events
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY event_id
    ORDER BY event_timestamp DESC, _source_object DESC
) = 1;
