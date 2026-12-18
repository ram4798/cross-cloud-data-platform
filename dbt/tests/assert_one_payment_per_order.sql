SELECT order_id
FROM {{ ref('stg_payments') }}
GROUP BY order_id
HAVING COUNT(*) > 1
