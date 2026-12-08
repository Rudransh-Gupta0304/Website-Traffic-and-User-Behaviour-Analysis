-- Q1. Overall website activity: events, visitors, and sessions (human traffic).
SELECT
    COUNT(*) AS total_events,
    COUNT(DISTINCT v.visitor_id) AS unique_visitors,
    COUNT(DISTINCT f.session_id) AS total_sessions
FROM FACT_WEB_EVENT f
JOIN DIM_VISITOR v ON f.visitor_key = v.visitor_key
WHERE f.is_bot = 0;

-- Q2. Bounce rate: human sessions containing exactly one page_view event.
-- This definition is stated explicitly so it can be checked consistently.
-- Q2. Bounce rate:
-- A bounced session has exactly one event, and that event is page_view.
-- Denominator: human sessions containing at least one page_view.

WITH session_stats AS (
    SELECT
        f.session_id,
        COUNT(*) AS total_events,
        SUM(
            CASE WHEN e.event_type = 'page_view'
            THEN 1 ELSE 0 END
        ) AS page_view_count
    FROM FACT_WEB_EVENT f
    JOIN DIM_EVENT_TYPE e
        ON f.event_type_key = e.event_type_key
    WHERE f.is_bot = 0
      AND f.session_id IS NOT NULL
    GROUP BY f.session_id
)

SELECT
    COUNT(*) AS sessions_with_page_views,
    SUM(
        CASE
            WHEN total_events = 1 AND page_view_count = 1
            THEN 1 ELSE 0
        END
    ) AS bounced_sessions,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN total_events = 1 AND page_view_count = 1
                THEN 1 ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS bounce_rate_percent
FROM session_stats
WHERE page_view_count > 0;

-- Q3. Conversion funnel: sessions reaching each event stage.
WITH session_stages AS (
    SELECT
        f.session_id,
        MAX(CASE WHEN e.event_type = 'page_view' THEN 1 ELSE 0 END) AS reached_page_view,
        MAX(CASE WHEN e.event_type = 'product_view' THEN 1 ELSE 0 END) AS reached_product_view,
        MAX(CASE WHEN e.event_type = 'add_to_cart' THEN 1 ELSE 0 END) AS reached_add_to_cart,
        MAX(CASE WHEN e.event_type = 'begin_checkout' THEN 1 ELSE 0 END) AS reached_checkout,
        MAX(CASE WHEN e.event_type = 'purchase' THEN 1 ELSE 0 END) AS reached_purchase
    FROM FACT_WEB_EVENT f
    JOIN DIM_EVENT_TYPE e ON f.event_type_key = e.event_type_key
    WHERE f.is_bot = 0 AND f.session_id IS NOT NULL
    GROUP BY f.session_id
)
SELECT 'Page View' AS funnel_stage, SUM(reached_page_view) AS sessions
FROM session_stages
UNION ALL
SELECT 'Product View', SUM(reached_product_view) FROM session_stages
UNION ALL
SELECT 'Add to Cart', SUM(reached_add_to_cart) FROM session_stages
UNION ALL
SELECT 'Begin Checkout', SUM(reached_checkout) FROM session_stages
UNION ALL
SELECT 'Purchase', SUM(reached_purchase) FROM session_stages;

-- Q4. Top pages by page-view events.
SELECT
    p.page_url,
    p.page_type,
    COUNT(*) AS page_views
FROM FACT_WEB_EVENT f
JOIN DIM_PAGE p ON f.page_key = p.page_key
JOIN DIM_EVENT_TYPE e ON f.event_type_key = e.event_type_key
WHERE f.is_bot = 0
  AND e.event_type = 'page_view'
GROUP BY p.page_url, p.page_type
ORDER BY page_views DESC, p.page_url
LIMIT 10;

-- Q5. Traffic source performance by unique visitors and sessions.
SELECT
    s.source_name,
    s.source_group,
    COUNT(DISTINCT f.visitor_key) AS unique_visitors,
    COUNT(DISTINCT f.session_id) AS sessions,
    COUNT(*) AS events
FROM FACT_WEB_EVENT f
JOIN DIM_TRAFFIC_SOURCE s ON f.source_key = s.source_key
WHERE f.is_bot = 0
GROUP BY s.source_name, s.source_group
ORDER BY sessions DESC, unique_visitors DESC;

-- Q6. Daily traffic trend with previous-day comparison using LAG().
WITH daily_traffic AS (
    SELECT
        d.date_value,
        COUNT(DISTINCT f.session_id) AS sessions
    FROM FACT_WEB_EVENT f
    JOIN DIM_DATE d ON f.date_key = d.date_key
    WHERE f.is_bot = 0
    GROUP BY d.date_value
)
SELECT
    date_value,
    sessions,
    LAG(sessions) OVER (ORDER BY date_value) AS previous_day_sessions,
    sessions - LAG(sessions) OVER (ORDER BY date_value) AS change_from_previous_day
FROM daily_traffic
ORDER BY date_value;

-- Q7. Device performance by sessions and purchase sessions.
WITH device_sessions AS (
    SELECT
        f.device_key,
        f.session_id,
        MAX(CASE WHEN e.event_type = 'purchase' THEN 1 ELSE 0 END) AS made_purchase
    FROM FACT_WEB_EVENT f
    JOIN DIM_EVENT_TYPE e ON f.event_type_key = e.event_type_key
    WHERE f.is_bot = 0 AND f.session_id IS NOT NULL
    GROUP BY f.device_key, f.session_id
)
SELECT
    d.device_type,
    COUNT(*) AS sessions,
    SUM(ds.made_purchase) AS purchase_sessions,
    ROUND(100.0 * SUM(ds.made_purchase) / NULLIF(COUNT(*), 0), 2)
        AS purchase_session_rate_percent
FROM device_sessions ds
JOIN DIM_DEVICE d ON ds.device_key = d.device_key
GROUP BY d.device_type
ORDER BY sessions DESC;
