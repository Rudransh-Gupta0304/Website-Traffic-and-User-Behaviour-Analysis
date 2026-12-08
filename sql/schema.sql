PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS DIM_VISITOR (
    visitor_key INTEGER PRIMARY KEY,
    visitor_id TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS DIM_PAGE (
    page_key INTEGER PRIMARY KEY,
    page_id TEXT UNIQUE,
    page_url TEXT NOT NULL UNIQUE,
    page_type TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS DIM_TRAFFIC_SOURCE (
    source_key INTEGER PRIMARY KEY,
    source_id TEXT UNIQUE,
    source_name TEXT NOT NULL UNIQUE,
    source_group TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS DIM_DEVICE (
    device_key INTEGER PRIMARY KEY,
    device_type TEXT NOT NULL UNIQUE
        CHECK (device_type IN ('Desktop', 'Mobile', 'Tablet', 'Unknown'))
);

CREATE TABLE IF NOT EXISTS DIM_EVENT_TYPE (
    event_type_key INTEGER PRIMARY KEY,
    event_type TEXT NOT NULL UNIQUE
        CHECK (event_type IN (
            'page_view', 'product_view', 'add_to_cart',
            'begin_checkout', 'purchase', 'unknown'
        ))
);

CREATE TABLE IF NOT EXISTS DIM_DATE (
    date_key INTEGER PRIMARY KEY,
    date_value TEXT NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    day INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31)
);

CREATE TABLE IF NOT EXISTS FACT_WEB_EVENT (
    event_key INTEGER PRIMARY KEY,
    event_id TEXT NOT NULL UNIQUE,
    visitor_key INTEGER NOT NULL,
    page_key INTEGER NOT NULL,
    source_key INTEGER NOT NULL,
    device_key INTEGER NOT NULL,
    event_type_key INTEGER NOT NULL,
    date_key INTEGER,
    event_timestamp_utc TEXT,
    session_id TEXT,
    user_agent TEXT,
    is_bot INTEGER NOT NULL DEFAULT 0 CHECK (is_bot IN (0, 1)),
    FOREIGN KEY (visitor_key) REFERENCES DIM_VISITOR(visitor_key),
    FOREIGN KEY (page_key) REFERENCES DIM_PAGE(page_key),
    FOREIGN KEY (source_key) REFERENCES DIM_TRAFFIC_SOURCE(source_key),
    FOREIGN KEY (device_key) REFERENCES DIM_DEVICE(device_key),
    FOREIGN KEY (event_type_key) REFERENCES DIM_EVENT_TYPE(event_type_key),
    FOREIGN KEY (date_key) REFERENCES DIM_DATE(date_key)
);

CREATE INDEX IF NOT EXISTS idx_fact_visitor ON FACT_WEB_EVENT(visitor_key);
CREATE INDEX IF NOT EXISTS idx_fact_page ON FACT_WEB_EVENT(page_key);
CREATE INDEX IF NOT EXISTS idx_fact_source ON FACT_WEB_EVENT(source_key);
CREATE INDEX IF NOT EXISTS idx_fact_device ON FACT_WEB_EVENT(device_key);
CREATE INDEX IF NOT EXISTS idx_fact_event_type ON FACT_WEB_EVENT(event_type_key);
CREATE INDEX IF NOT EXISTS idx_fact_date ON FACT_WEB_EVENT(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_session ON FACT_WEB_EVENT(session_id);
