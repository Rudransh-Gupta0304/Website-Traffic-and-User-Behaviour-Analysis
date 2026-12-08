/*
PROJECT: Website Traffic and User Behaviour Analysis
DATABASE: Oracle SQL
PURPOSE: Load cleaned CSVs, derive sessions, calculate KPIs, create views.

SOURCE FILES (data/clean):
  raw_events_clean.csv       4,604 rows; 9 columns
  pages_clean.csv               21 rows; 3 columns
  traffic_sources_clean.csv      6 rows; 3 columns
  sessions_clean.csv          1,857 rows; validation reference only

IMPORTANT:
- This script is prepared for Oracle. It has NOT been executed against your Oracle account.
- Import CSV files into the matching tables after running SECTION 1.
- Keep EVENT_ID and EVENT_TIMESTAMP as VARCHAR2 in the import table.
- EVENT_TIMESTAMP values in the cleaned events file are UTC strings ending in Z.
- Run sections in order. Sections 4 and 5 create tables; drop them first before rerunning.
*/

-- =========================================================
-- SECTION 1: CREATE IMPORT TABLES
-- =========================================================
CREATE TABLE RAW_EVENTS_CLEAN (
    EVENT_ID         VARCHAR2(30),
    VISITOR_ID       VARCHAR2(100),
    EVENT_TIMESTAMP  VARCHAR2(40),
    PAGE_URL         VARCHAR2(500),
    EVENT_TYPE       VARCHAR2(100),
    TRAFFIC_SOURCE   VARCHAR2(100),
    DEVICE_TYPE      VARCHAR2(100),
    USER_AGENT       VARCHAR2(1000),
    IS_BOT           VARCHAR2(10)
);

CREATE TABLE PAGES_CLEAN (
    PAGE_ID   VARCHAR2(10),
    PAGE_URL  VARCHAR2(500),
    PAGE_TYPE VARCHAR2(100)
);

CREATE TABLE TRAFFIC_SOURCES_CLEAN (
    SOURCE_ID    VARCHAR2(10),
    SOURCE_NAME  VARCHAR2(100),
    SOURCE_GROUP VARCHAR2(100)
);

-- Optional validation table. Do not use this to derive sessions;
-- SESSIONISED_EVENTS below derives sessions from raw events in SQL.
CREATE TABLE SESSIONS_CLEAN_REFERENCE (
    SESSION_ID       VARCHAR2(150),
    VISITOR_ID       VARCHAR2(100),
    SESSION_START    VARCHAR2(50),
    EVENT_COUNT      NUMBER,
    PAGE_VIEW_EVENTS NUMBER,
    DISTINCT_PAGES   NUMBER,
    TRAFFIC_SOURCE   VARCHAR2(100),
    SOURCE_GROUP     VARCHAR2(100),
    DEVICE_TYPE      VARCHAR2(100),
    LANDING_PAGE     VARCHAR2(500),
    LANDING_PAGE_TYPE VARCHAR2(100),
    CONVERTED        VARCHAR2(10)
);

-- =========================================================
-- SECTION 2: IMPORT THE CSV FILES
-- =========================================================
-- Import:
-- raw_events_clean.csv       -> RAW_EVENTS_CLEAN
-- pages_clean.csv            -> PAGES_CLEAN
-- traffic_sources_clean.csv  -> TRAFFIC_SOURCES_CLEAN
-- sessions_clean.csv         -> SESSIONS_CLEAN_REFERENCE (optional)
--
-- Use CSV header matching / skip the first header row.
-- For RAW_EVENTS_CLEAN, import all 9 columns in the exact CSV order.
-- For TRAFFIC_SOURCES_CLEAN, include SOURCE_ID, SOURCE_NAME, SOURCE_GROUP.

-- =========================================================
-- SECTION 3: VERIFY IMPORT COUNTS AND DATA QUALITY
-- =========================================================
SELECT COUNT(*) AS EVENT_ROWS FROM RAW_EVENTS_CLEAN;       -- expected 4604
SELECT COUNT(*) AS PAGE_ROWS FROM PAGES_CLEAN;             -- expected 21
SELECT COUNT(*) AS SOURCE_ROWS FROM TRAFFIC_SOURCES_CLEAN; -- expected 6

SELECT
  COUNT(*) AS TOTAL_EVENTS,
  SUM(CASE WHEN LOWER(TRIM(IS_BOT)) IN ('true','1','yes','y') THEN 1 ELSE 0 END) AS BOT_EVENTS,
  SUM(CASE WHEN LOWER(TRIM(IS_BOT)) IN ('true','1','yes','y') THEN 0 ELSE 1 END) AS HUMAN_EVENTS
FROM RAW_EVENTS_CLEAN;
-- Expected: 4604 total, 377 bots, 4227 human events.

-- The cleaned file has 10 invalid timestamp rows; these remain in the
-- event total but are excluded from session-based calculations.
SELECT COUNT(*) AS INVALID_TIMESTAMP_ROWS
FROM RAW_EVENTS_CLEAN
WHERE CASE
        WHEN VALIDATE_CONVERSION(
          REPLACE(TRIM(EVENT_TIMESTAMP),'Z','')
          AS TIMESTAMP, 'YYYY-MM-DD"T"HH24:MI:SS'
        ) = 1 THEN 0
        ELSE 1
      END = 1;

SELECT COUNT(*) AS MISSING_VISITOR_ROWS
FROM RAW_EVENTS_CLEAN
WHERE VISITOR_ID IS NULL OR TRIM(VISITOR_ID) IS NULL;
-- Expected in supplied cleaned file: 0.

-- =========================================================
-- SECTION 4: DERIVE HUMAN SESSIONS FROM RAW EVENTS
-- =========================================================
-- New session begins only when the gap is MORE THAN 30 minutes.
-- Valid timestamps are UTC. Bots, invalid timestamps, and missing
-- visitor IDs are excluded from sessionisation, not from event totals.

CREATE TABLE SESSIONISED_EVENTS AS
WITH PARSED_EVENTS AS (
  SELECT R.*,
         CASE
           WHEN VALIDATE_CONVERSION(
             REPLACE(TRIM(EVENT_TIMESTAMP),'Z','')
             AS TIMESTAMP, 'YYYY-MM-DD"T"HH24:MI:SS'
           ) = 1
           THEN TO_TIMESTAMP(
             REPLACE(TRIM(EVENT_TIMESTAMP),'Z',''),
             'YYYY-MM-DD"T"HH24:MI:SS'
           )
           ELSE CAST(NULL AS TIMESTAMP)
         END AS EVENT_TS_UTC
  FROM RAW_EVENTS_CLEAN R
),
HUMAN_VALID AS (
  SELECT P.*,
         LAG(EVENT_TS_UTC) OVER (
           PARTITION BY TRIM(VISITOR_ID)
           ORDER BY EVENT_TS_UTC, EVENT_ID
         ) AS PREVIOUS_TS
  FROM PARSED_EVENTS P
  WHERE LOWER(TRIM(IS_BOT)) NOT IN ('true','1','yes','y')
    AND VISITOR_ID IS NOT NULL
    AND TRIM(VISITOR_ID) IS NOT NULL
    AND EVENT_TS_UTC IS NOT NULL
),
SESSION_BREAKS AS (
  SELECT H.*,
         CASE
           WHEN PREVIOUS_TS IS NULL THEN 1
           WHEN EVENT_TS_UTC - PREVIOUS_TS > INTERVAL '30' MINUTE THEN 1
           ELSE 0
         END AS NEW_SESSION_FLAG
  FROM HUMAN_VALID H
),
NUMBERED_EVENTS AS (
  SELECT B.*,
         SUM(NEW_SESSION_FLAG) OVER (
           PARTITION BY VISITOR_ID
           ORDER BY EVENT_TS_UTC, EVENT_ID
           ROWS UNBOUNDED PRECEDING
         ) AS SESSION_NUMBER
  FROM SESSION_BREAKS B
)
SELECT
  EVENT_ID,
  VISITOR_ID,
  EVENT_TS_UTC,
  PAGE_URL,
  LOWER(TRIM(EVENT_TYPE)) AS EVENT_TYPE,
  NVL(TRIM(TRAFFIC_SOURCE),'Other') AS TRAFFIC_SOURCE,
  NVL(TRIM(DEVICE_TYPE),'Unknown') AS DEVICE_TYPE,
  USER_AGENT,
  VISITOR_ID || '_S' || TO_CHAR(SESSION_NUMBER) AS SESSION_ID
FROM NUMBERED_EVENTS;

SELECT COUNT(*) AS SESSIONISED_EVENT_ROWS FROM SESSIONISED_EVENTS;
-- Expected: 4218 sessionised human event rows.

-- =========================================================
-- SECTION 5: BUILD ONE ROW PER SESSION
-- =========================================================
CREATE TABLE SESSION_SUMMARY AS
WITH SESSION_AGG AS (
  SELECT
    SESSION_ID,
    MIN(VISITOR_ID) AS VISITOR_ID,
    MIN(EVENT_TS_UTC) AS SESSION_START,
    MAX(EVENT_TS_UTC) AS SESSION_END,
    COUNT(*) AS TOTAL_EVENTS,
    SUM(CASE WHEN EVENT_TYPE='page_view' THEN 1 ELSE 0 END) AS PAGE_VIEW_EVENTS,
    SUM(CASE WHEN EVENT_TYPE='purchase' THEN 1 ELSE 0 END) AS PURCHASE_EVENTS,
    MIN(TRAFFIC_SOURCE) KEEP (DENSE_RANK FIRST ORDER BY EVENT_TS_UTC, EVENT_ID) AS TRAFFIC_SOURCE,
    MIN(DEVICE_TYPE) KEEP (DENSE_RANK FIRST ORDER BY EVENT_TS_UTC, EVENT_ID) AS DEVICE_TYPE,
    MIN(PAGE_URL) KEEP (DENSE_RANK FIRST ORDER BY EVENT_TS_UTC, EVENT_ID) AS LANDING_PAGE
  FROM SESSIONISED_EVENTS
  GROUP BY SESSION_ID
)
SELECT
  SESSION_ID,
  VISITOR_ID,
  SESSION_START,
  SESSION_END,
  TOTAL_EVENTS,
  PAGE_VIEW_EVENTS,
  CASE WHEN TOTAL_EVENTS=1 AND PAGE_VIEW_EVENTS=1 THEN 1 ELSE 0 END AS IS_BOUNCED,
  CASE WHEN PURCHASE_EVENTS>0 THEN 1 ELSE 0 END AS IS_CONVERTED,
  TRAFFIC_SOURCE,
  DEVICE_TYPE,
  LANDING_PAGE
FROM SESSION_AGG;

SELECT COUNT(*) AS HUMAN_SESSIONS FROM SESSION_SUMMARY;
-- Expected: 1857.

-- =========================================================
-- SECTION 6: SEVEN SUBMISSION QUERIES (Q1-Q7)
-- These queries correspond to the seven Oracle SQL report figures.
-- Expected values are calculated from the supplied cleaned dataset;
-- they are validation references, not evidence of Oracle execution.
-- =========================================================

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
-- Expected: 4604 total | 4227 human | 377 bot.

-- Q2. Bounce Rate Calculation
-- A bounce is a human session with exactly one event, which is page_view.
-- Denominator: human sessions containing at least one page_view.
SELECT
    SUM(IS_BOUNCED) AS BOUNCED_SESSIONS,
    SUM(CASE WHEN PAGE_VIEW_EVENTS > 0 THEN 1 ELSE 0 END) AS ELIGIBLE_SESSIONS,
    ROUND(
        100 * SUM(IS_BOUNCED) /
        NULLIF(SUM(CASE WHEN PAGE_VIEW_EVENTS > 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS BOUNCE_RATE_PERCENT
FROM SESSION_SUMMARY;
-- Expected: 685 bounced | 1831 eligible | 37.41%.

-- Q3. Conversion Rate Calculation
-- A converted session contains at least one purchase event.
-- Denominator: all human sessions.
SELECT
    SUM(IS_CONVERTED) AS CONVERTED_SESSIONS,
    COUNT(*) AS HUMAN_SESSIONS,
    ROUND(
        100 * SUM(IS_CONVERTED) / NULLIF(COUNT(*), 0),
        2
    ) AS CONVERSION_RATE_PERCENT
FROM SESSION_SUMMARY;
-- Expected: 149 converted | 1857 human sessions | 8.02%.

-- Q4. Traffic Source Performance
SELECT
    TRAFFIC_SOURCE,
    COUNT(*) AS TOTAL_SESSIONS,
    SUM(IS_CONVERTED) AS CONVERTED_SESSIONS,
    ROUND(
        100 * SUM(IS_CONVERTED) / NULLIF(COUNT(*), 0),
        2
    ) AS CONVERSION_RATE_PERCENT
FROM SESSION_SUMMARY
GROUP BY TRAFFIC_SOURCE
ORDER BY TOTAL_SESSIONS DESC, TRAFFIC_SOURCE;
-- Expected rows (sessions | converted | conversion rate):
-- Organic Search 390 | 39 | 10.00%
-- Paid Search     382 | 38 |  9.95%
-- Direct          371 | 24 |  6.47%
-- Referral        355 | 23 |  6.48%
-- Social          351 | 25 |  7.12%
-- Other             8 |  0 |  0.00%.

-- Q5. Device-wise Traffic Analysis
SELECT
    DEVICE_TYPE,
    COUNT(*) AS TOTAL_SESSIONS,
    SUM(IS_CONVERTED) AS CONVERTED_SESSIONS,
    ROUND(
        100 * SUM(IS_CONVERTED) / NULLIF(COUNT(*), 0),
        2
    ) AS CONVERSION_RATE_PERCENT
FROM SESSION_SUMMARY
GROUP BY DEVICE_TYPE
ORDER BY TOTAL_SESSIONS DESC, DEVICE_TYPE;
-- Expected rows (sessions | converted | conversion rate):
-- Mobile  673 | 50 | 7.43%
-- Desktop 596 | 47 | 7.89%
-- Tablet  584 | 52 | 8.90%
-- Unknown   4 |  0 | 0.00%.

-- Q6. Page Type / Category Analysis
-- Counts human page_view events grouped by the page_type lookup.
SELECT
    P.PAGE_TYPE,
    COUNT(*) AS TOTAL_PAGE_VIEWS
FROM SESSIONISED_EVENTS E
JOIN PAGES_CLEAN P
    ON P.PAGE_URL = E.PAGE_URL
WHERE E.EVENT_TYPE = 'page_view'
GROUP BY P.PAGE_TYPE
ORDER BY TOTAL_PAGE_VIEWS DESC, P.PAGE_TYPE;
-- Expected: category 485; search 470; home 463;
-- content 409; unknown 6.

-- Q7. Monthly Traffic Trend
-- Counts human sessions by the month in which each session started.
SELECT
    TO_CHAR(TRUNC(SESSION_START, 'MM'), 'YYYY-MM') AS TRAFFIC_MONTH,
    COUNT(*) AS TOTAL_SESSIONS
FROM SESSION_SUMMARY
GROUP BY TRUNC(SESSION_START, 'MM')
ORDER BY TRUNC(SESSION_START, 'MM');
-- Expected: 2026-01 = 504; 2026-02 = 1289; 2026-03 = 64.

-- =========================================================
-- SECTION 7: CREATE REUSABLE VIEWS
-- =========================================================
CREATE OR REPLACE VIEW VW_SESSION_SUMMARY AS
SELECT * FROM SESSION_SUMMARY;

CREATE OR REPLACE VIEW VW_TRAFFIC_SOURCE_PERFORMANCE AS
SELECT
  TRAFFIC_SOURCE,
  COUNT(*) AS SESSIONS,
  SUM(IS_CONVERTED) AS CONVERTED_SESSIONS,
  ROUND(100*SUM(IS_CONVERTED)/NULLIF(COUNT(*),0),2) AS CONVERSION_RATE_PERCENT
FROM SESSION_SUMMARY
GROUP BY TRAFFIC_SOURCE;

CREATE OR REPLACE VIEW VW_PAGE_PERFORMANCE AS
SELECT E.PAGE_URL, P.PAGE_TYPE, COUNT(*) AS PAGE_VIEWS
FROM SESSIONISED_EVENTS E
LEFT JOIN PAGES_CLEAN P ON P.PAGE_URL=E.PAGE_URL
WHERE E.EVENT_TYPE='page_view'
GROUP BY E.PAGE_URL, P.PAGE_TYPE;

-- Test the views.
SELECT * FROM VW_SESSION_SUMMARY FETCH FIRST 10 ROWS ONLY;
SELECT * FROM VW_TRAFFIC_SOURCE_PERFORMANCE ORDER BY SESSIONS DESC;
SELECT * FROM VW_PAGE_PERFORMANCE ORDER BY PAGE_VIEWS DESC;

-- =========================================================
-- SECTION 8: OPTIONAL VALIDATION AGAINST PYTHON SESSION CSV
-- =========================================================
-- Import sessions_clean.csv into SESSIONS_CLEAN_REFERENCE.
-- Compare total session counts and converted-session counts.
SELECT
  (SELECT COUNT(*) FROM SESSION_SUMMARY) AS SQL_SESSIONS,
  (SELECT COUNT(*) FROM SESSIONS_CLEAN_REFERENCE) AS PYTHON_REFERENCE_SESSIONS,
  (SELECT SUM(IS_CONVERTED) FROM SESSION_SUMMARY) AS SQL_CONVERTED,
  (SELECT COUNT(*) FROM SESSIONS_CLEAN_REFERENCE
     WHERE LOWER(TRIM(CONVERTED)) IN ('true','1','yes','y')) AS PYTHON_REFERENCE_CONVERTED
FROM DUAL;

-- NOTE ON RE-RUNNING:
-- SESSIONISED_EVENTS and SESSION_SUMMARY are created with CREATE TABLE AS.
-- To rerun Sections 4-5, first run:
-- DROP TABLE SESSION_SUMMARY PURGE;
-- DROP TABLE SESSIONISED_EVENTS PURGE;
-- Drop order matters because SESSION_SUMMARY is derived from SESSIONISED_EVENTS.
