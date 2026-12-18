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
    FROM {{ ref('stg_events') }}
)
SELECT
    *,
    ROUND(
        100.0 * checkout_sessions
        / NULLIF(total_sessions, 0),
        2
    ) AS checkout_rate_pct
FROM sessions
