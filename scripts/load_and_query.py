"""
P8 - Load cleaned CSVs into SQLite and export every query result.

Run from the project root:
    python scripts/load_and_query.py

Expected inputs:
    data/clean/raw_events_clean.csv
    data/clean/pages_clean.csv
    data/clean/traffic_sources_clean.csv
    sql/schema.sql
    sql/queries.sql

Outputs:
    data/website_traffic.db
    reports/sql_results/query_01.csv ... query_07.csv
"""

from pathlib import Path
import sqlite3
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
SQL = ROOT / "sql"
REPORTS = ROOT / "reports" / "sql_results"

EVENTS_CSV = CLEAN / "raw_events_clean.csv"
PAGES_CSV = CLEAN / "pages_clean.csv"
SOURCES_CSV = CLEAN / "traffic_sources_clean.csv"
SCHEMA_FILE = SQL / "schema.sql"
QUERIES_FILE = SQL / "queries.sql"
DB_FILE = ROOT / "data" / "website_traffic.db"

def read_inputs():
    events = pd.read_csv(EVENTS_CSV, dtype="string")
    pages = pd.read_csv(PAGES_CSV, dtype="string")
    sources = pd.read_csv(SOURCES_CSV, dtype="string")
    return events, pages, sources

def build_sessions(events):
    """Create provisional 30-minute sessions after UTC timestamp normalisation."""
    events = events.copy()
    events["_ts"] = pd.to_datetime(events["event_timestamp"], errors="coerce", utc=True)
    events = events.sort_values(["visitor_id", "_ts", "event_id"], na_position="last")
    events["session_id"] = pd.NA

    # Missing/invalid timestamps cannot be safely assigned to time-based sessions.
    valid = events["_ts"].notna()
    valid_events = events.loc[valid].copy()

    gap = valid_events.groupby("visitor_id")["_ts"].diff()
    new_session = gap.isna() | (gap > pd.Timedelta(minutes=30))
    session_number = new_session.groupby(valid_events["visitor_id"]).cumsum()

    valid_events["session_id"] = (
        valid_events["visitor_id"].astype(str)
        + "_S"
        + session_number.astype(int).astype(str).str.zfill(4)
    )
    events.loc[valid_events.index, "session_id"] = valid_events["session_id"]

    # Invalid-time events are retained and assigned isolated IDs, not guessed sessions.
    # Invalid timestamps cannot be assigned to a valid session.
    # Keep their session_id NULL so session-based SQL excludes them.
    invalid_idx = events.index[~valid]
    events.loc[invalid_idx, "session_id"] = pd.NA
    events["_date"] = events["_ts"].dt.strftime("%Y-%m-%d")
    return events

def main():
    for path in [EVENTS_CSV, PAGES_CSV, SOURCES_CSV, SCHEMA_FILE, QUERIES_FILE]:
        if not path.exists():
            raise FileNotFoundError(f"Required file not found: {path}")

    events, pages, sources = read_inputs()
    events = build_sessions(events)

    print("\n--- SESSION DEBUG ---")

    print("Total events:", len(events))
    print("Unique sessions:", events["session_id"].nunique())

    print("\nEvents per session:")
    print(events.groupby("session_id").size().value_counts().sort_index())

    print("\nSample sessions:")
    print(
    events.groupby("session_id")
    .size()
    .sort_values(ascending=False)
    .head(10)
)

    # Fill lookup gaps defensively so every event can reference a dimension row.
    for col, fallback in [
        ("visitor_id", "UNKNOWN_NO_EVENT_ID"),
        ("page_url", "/unknown"),
        ("traffic_source", "Other"),
        ("device_type", "Unknown"),
        ("event_type", "unknown"),
    ]:
        events[col] = events[col].fillna(fallback).astype(str)

    pages["page_url"] = pages["page_url"].fillna("/unknown").astype(str)
    if not pages["page_url"].eq("/unknown").any() and events["page_url"].eq("/unknown").any():
        pages = pd.concat([pages, pd.DataFrame([{
            "page_id": "P_UNKNOWN", "page_url": "/unknown", "page_type": "unknown"
        }])], ignore_index=True)

    source_names = set(sources["source_name"].fillna("").astype(str))
    needed_sources = set(events["traffic_source"].astype(str))
    for name in sorted(needed_sources - source_names):
        sources = pd.concat([sources, pd.DataFrame([{
            "source_id": "S_" + re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").upper(),
            "source_name": name,
            "source_group": name if name == "Other" else "Other"
        }])], ignore_index=True)

    events["is_bot"] = events.get("is_bot", pd.Series(False, index=events.index)).astype(str).str.lower().isin(
        ["true", "1", "yes"]
    ).astype(int)

    # Prepare dimension values.
    device_values = sorted(set(events["device_type"]) | {"Unknown"})
    event_values = sorted(set(events["event_type"]) | {"unknown"})
    allowed_events = {"page_view", "product_view", "add_to_cart", "begin_checkout", "purchase", "unknown"}
    events.loc[~events["event_type"].isin(allowed_events), "event_type"] = "unknown"
    event_values = sorted(set(events["event_type"]))

    # Dates are based only on valid UTC timestamps.
    events["_date"] = pd.to_datetime(events["event_timestamp"], errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
    date_values = sorted(events["_date"].dropna().unique())

    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    if DB_FILE.exists():
        DB_FILE.unlink()

    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))

        # Load dimensions first.
        visitor_df = pd.DataFrame({"visitor_id": sorted(events["visitor_id"].unique())})
        visitor_df.to_sql("DIM_VISITOR", conn, if_exists="append", index=False)

        page_df = pages[["page_id", "page_url", "page_type"]].drop_duplicates("page_url").copy()
        page_df["page_type"] = page_df["page_type"].fillna("unknown")
        page_df.to_sql("DIM_PAGE", conn, if_exists="append", index=False)

        source_df = sources[["source_id", "source_name", "source_group"]].drop_duplicates("source_name").copy()
        source_df["source_group"] = source_df["source_group"].fillna("Other")
        source_df.to_sql("DIM_TRAFFIC_SOURCE", conn, if_exists="append", index=False)

        pd.DataFrame({"device_type": device_values}).to_sql("DIM_DEVICE", conn, if_exists="append", index=False)
        pd.DataFrame({"event_type": event_values}).to_sql("DIM_EVENT_TYPE", conn, if_exists="append", index=False)

        date_rows = []
        for value in date_values:
            dt = pd.Timestamp(value)
            date_rows.append({
                "date_key": int(dt.strftime("%Y%m%d")),
                "date_value": value,
                "year": dt.year,
                "month": dt.month,
                "day": dt.day
            })
        if date_rows:
            pd.DataFrame(date_rows).to_sql("DIM_DATE", conn, if_exists="append", index=False)

        # Read generated surrogate keys back from SQLite.
        visitor_map = pd.read_sql_query("SELECT visitor_key, visitor_id FROM DIM_VISITOR", conn).set_index("visitor_id")["visitor_key"].to_dict()
        page_map = pd.read_sql_query("SELECT page_key, page_url FROM DIM_PAGE", conn).set_index("page_url")["page_key"].to_dict()
        source_map = pd.read_sql_query("SELECT source_key, source_name FROM DIM_TRAFFIC_SOURCE", conn).set_index("source_name")["source_key"].to_dict()
        device_map = pd.read_sql_query("SELECT device_key, device_type FROM DIM_DEVICE", conn).set_index("device_type")["device_key"].to_dict()
        event_map = pd.read_sql_query("SELECT event_type_key, event_type FROM DIM_EVENT_TYPE", conn).set_index("event_type")["event_type_key"].to_dict()
        date_map = pd.read_sql_query("SELECT date_key, date_value FROM DIM_DATE", conn).set_index("date_value")["date_key"].to_dict()

        fact = pd.DataFrame({
            "event_id": events["event_id"].astype(str),
            "visitor_key": events["visitor_id"].map(visitor_map),
            "page_key": events["page_url"].map(page_map),
            "source_key": events["traffic_source"].map(source_map),
            "device_key": events["device_type"].map(device_map),
            "event_type_key": events["event_type"].map(event_map),
            "date_key": events["_date"].map(date_map),
            "event_timestamp_utc": pd.to_datetime(events["event_timestamp"], errors="coerce", utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "session_id": events["session_id"],
            "user_agent": events["user_agent"],
            "is_bot": events["is_bot"]
        })
        fact.to_sql("FACT_WEB_EVENT", conn, if_exists="append", index=False)

        # Validate foreign keys before running queries.
        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise RuntimeError(f"Foreign-key validation failed: {fk_errors[:10]}")

        # Execute semicolon-separated SELECT statements and export each result.
        query_text = QUERIES_FILE.read_text(encoding="utf-8")
        statements = [part.strip() for part in query_text.split(";") if part.strip()]
        query_number = 0
        for statement in statements:
            if not re.search(r"\bSELECT\b|\bWITH\b", statement, re.IGNORECASE):
                continue
            query_number += 1
            result = pd.read_sql_query(statement, conn)
            out_file = REPORTS / f"query_{query_number:02d}.csv"
            result.to_csv(out_file, index=False)
            print(f"Saved {out_file.relative_to(ROOT)} ({len(result)} rows)")

    print("\nP8 database loading and query execution completed.")
    print(f"Database: {DB_FILE.relative_to(ROOT)}")
    print(f"Events loaded: {len(events)}")
    print(f"Queries exported: {query_number}")

if __name__ == "__main__":
    main()
