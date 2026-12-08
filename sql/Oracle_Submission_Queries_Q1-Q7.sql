/*
PROJECT: Website Traffic and User Behaviour Analysis
FILE: Oracle_Submission_Queries_Q1-Q7.sql

Run this file in Oracle SQL Developer AFTER importing the CSV files and
successfully running Sections 1-5 of Oracle_SQL_Scripts.sql.

Required tables:
  RAW_EVENTS_CLEAN
  SESSIONISED_EVENTS
  SESSION_SUMMARY
  PAGES_CLEAN

The expected values in comments are reference values calculated from the
provided cleaned dataset. They are not proof of live Oracle execution.
*/

-- Q1. Total Events, Human Events and Bot Events
SELECT
    COUNT(*) AS TOTAL_EVENTS,
    SUM(CASE
        WHEN LOWER(TRIM(IS_BOT)) IN ('true','1','yes','y') THEN 0
        ELSE 1
    END) AS HUMAN_EVENTS,
    SUM(CASE
        WHEN LOWER(TRIM(IS_BOT)) IN ('true','1','yes','y') THEN 1
        ELSE 0
    END) AS BOT_EVENTS
FROM RAW_EVENTS_CLEAN;
-- Expected: 4604 | 4227 | 377.

-- Q2. Bounce Rate Calculation
SELECT
    SUM(IS_BOUNCED) AS BOUNCED_SESSIONS,
    SUM(CASE WHEN PAGE_VIEW_EVENTS > 0 THEN 1 ELSE 0 END) AS ELIGIBLE_SESSIONS,
    ROUND(
        100 * SUM(IS_BOUNCED) /
        NULLIF(SUM(CASE WHEN PAGE_VIEW_EVENTS > 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS BOUNCE_RATE_PERCENT
FROM SESSION_SUMMARY;
-- Expected: 685 | 1831 | 37.41%.

-- Q3. Conversion Rate Calculation
SELECT
    SUM(IS_CONVERTED) AS CONVERTED_SESSIONS,
    COUNT(*) AS HUMAN_SESSIONS,
    ROUND(100 * SUM(IS_CONVERTED) / NULLIF(COUNT(*), 0), 2)
        AS CONVERSION_RATE_PERCENT
FROM SESSION_SUMMARY;
-- Expected: 149 | 1857 | 8.02%.

-- Q4. Traffic Source Performance
SELECT
    TRAFFIC_SOURCE,
    COUNT(*) AS TOTAL_SESSIONS,
    SUM(IS_CONVERTED) AS CONVERTED_SESSIONS,
    ROUND(100 * SUM(IS_CONVERTED) / NULLIF(COUNT(*), 0), 2)
        AS CONVERSION_RATE_PERCENT
FROM SESSION_SUMMARY
GROUP BY TRAFFIC_SOURCE
ORDER BY TOTAL_SESSIONS DESC, TRAFFIC_SOURCE;
-- Expected sessions: Organic Search 390; Paid Search 382; Direct 371;
-- Referral 355; Social 351; Other 8.

-- Q5. Device-wise Traffic Analysis
SELECT
    DEVICE_TYPE,
    COUNT(*) AS TOTAL_SESSIONS,
    SUM(IS_CONVERTED) AS CONVERTED_SESSIONS,
    ROUND(100 * SUM(IS_CONVERTED) / NULLIF(COUNT(*), 0), 2)
        AS CONVERSION_RATE_PERCENT
FROM SESSION_SUMMARY
GROUP BY DEVICE_TYPE
ORDER BY TOTAL_SESSIONS DESC, DEVICE_TYPE;
-- Expected rows (sessions | converted | rate):
-- Mobile 673 | 50 | 7.43%; Desktop 596 | 47 | 7.89%;
-- Tablet 584 | 52 | 8.90%; Unknown 4 | 0 | 0.00%.

-- Q6. Page Type / Category Analysis
SELECT
    P.PAGE_TYPE,
    COUNT(*) AS TOTAL_PAGE_VIEWS
FROM SESSIONISED_EVENTS E
JOIN PAGES_CLEAN P ON P.PAGE_URL = E.PAGE_URL
WHERE E.EVENT_TYPE = 'page_view'
GROUP BY P.PAGE_TYPE
ORDER BY TOTAL_PAGE_VIEWS DESC, P.PAGE_TYPE;
-- Expected: category 485; search 470; home 463; content 409; unknown 6.

-- Q7. Monthly Traffic Trend
SELECT
    TO_CHAR(TRUNC(SESSION_START, 'MM'), 'YYYY-MM') AS TRAFFIC_MONTH,
    COUNT(*) AS TOTAL_SESSIONS
FROM SESSION_SUMMARY
GROUP BY TRUNC(SESSION_START, 'MM')
ORDER BY TRUNC(SESSION_START, 'MM');
-- Expected: 2026-01 = 504; 2026-02 = 1289; 2026-03 = 64.
