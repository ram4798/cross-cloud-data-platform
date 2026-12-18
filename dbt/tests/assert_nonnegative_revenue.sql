SELECT order_id
FROM {{ ref('fact_orders') }}
WHERE revenue < 0 OR revenue IS NULL
