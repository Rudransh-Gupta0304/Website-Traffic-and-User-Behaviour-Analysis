"""
P9 - Website Traffic KPI Analysis and Charts

Run this from the project root:
    python scripts/analyze_traffic.py

Required inputs:
    data/clean/raw_events_clean.csv
    data/clean/pages_clean.csv
    data/clean/traffic_sources_clean.csv

Outputs:
    reports/kpis.json
    reports/charts/monthly_trend.png
    reports/charts/by_traffic_source.png
    reports/charts/by_page_category.png
    reports/charts/problem_area_bounce_rate.png

Assumptions are documented beside the relevant calculations below.
"""

from pathlib import Path
import json
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "clean"
REPORTS_DIR = ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

EVENTS_FILE = CLEAN_DIR / "raw_events_clean.csv"
PAGES_FILE = CLEAN_DIR / "pages_clean.csv"
SOURCES_FILE = CLEAN_DIR / "traffic_sources_clean.csv"

SESSION_GAP_MINUTES = 30


def require_files():
    for file_path in (EVENTS_FILE, PAGES_FILE, SOURCES_FILE):
        if not file_path.exists():
            raise FileNotFoundError(
                f"Missing required file: {file_path}\n"
                "Make sure all three cleaned CSVs are inside data/clean/."
            )


def load_data():
    events = pd.read_csv(EVENTS_FILE)
    pages = pd.read_csv(PAGES_FILE)
    sources = pd.read_csv(SOURCES_FILE)

    required_event_columns = {
        "event_id", "visitor_id", "event_timestamp", "page_url",
        "event_type", "traffic_source", "device_type", "user_agent", "is_bot"
    }
    missing = required_event_columns - set(events.columns)
    if missing:
        raise ValueError(f"raw_events_clean.csv is missing columns: {sorted(missing)}")

    if not {"page_url", "page_type"}.issubset(pages.columns):
        raise ValueError("pages_clean.csv must contain page_url and page_type.")
    if not {"source_name", "source_group"}.issubset(sources.columns):
        raise ValueError("traffic_sources_clean.csv must contain source_name and source_group.")

    # Convert all valid timezone-aware/naive timestamps to UTC.
    # Assumption: naive timestamps, if any, are interpreted as UTC because no
    # separate local-timezone field is supplied in the cleaned dataset.
    events["timestamp_utc"] = pd.to_datetime(
        events["event_timestamp"], errors="coerce", utc=True
    )

    # Normalise bot flag whether pandas reads it as bool, 0/1, or text.
    events["is_bot"] = (
        events["is_bot"].astype(str).str.strip().str.lower()
        .isin(["true", "1", "yes", "y"])
    )

    # Keep the source data unchanged; use a working copy for analysis.
    events["visitor_id"] = events["visitor_id"].fillna("").astype(str).str.strip()
    events["page_url"] = events["page_url"].fillna("/unknown").astype(str).str.strip()
    events["event_type"] = events["event_type"].fillna("unknown").astype(str).str.strip().str.lower()
    events["traffic_source"] = events["traffic_source"].fillna("Other").astype(str).str.strip()
    events["device_type"] = events["device_type"].fillna("Unknown").astype(str).str.strip()

    events = events.merge(
        pages[["page_url", "page_type"]].drop_duplicates("page_url"),
        on="page_url", how="left"
    )
    events["page_type"] = events["page_type"].fillna("unknown")

    # Add source group for breakdowns and traceability.
    events = events.merge(
        sources[["source_name", "source_group"]].drop_duplicates("source_name"),
        left_on="traffic_source", right_on="source_name", how="left"
    )
    events["source_group"] = events["source_group"].fillna("Other")

    return events, pages, sources


def add_sessions(events):
    """
    Sessionise separately for each visitor after UTC conversion.
    A new session starts when the gap from the previous event is > 30 minutes.
    Assumption: the project's session timeout is 30 minutes.
    """
    events = events.copy()
    events["session_id"] = pd.NA

    valid = events["timestamp_utc"].notna() & events["visitor_id"].ne("")
    valid_rows = events.loc[valid].sort_values(
        ["visitor_id", "timestamp_utc", "event_id"]
    ).copy()

    gaps = valid_rows.groupby("visitor_id")["timestamp_utc"].diff()
    starts = gaps.isna() | (gaps > pd.Timedelta(minutes=SESSION_GAP_MINUTES))
    sequence = starts.groupby(valid_rows["visitor_id"]).cumsum()

    valid_rows["session_id"] = (
        valid_rows["visitor_id"] + "_S" + sequence.astype(int).astype(str).str.zfill(5)
    )
    events.loc[valid_rows.index, "session_id"] = valid_rows["session_id"]

    # Do not guess sessions for rows with invalid timestamps or missing visitor IDs.
    # Such rows remain in event totals but are excluded from session-based KPIs.
    return events


def safe_pct(numerator, denominator):
    return round((100.0 * numerator / denominator), 2) if denominator else 0.0


def build_session_table(human_events):
    usable = human_events[
        human_events["session_id"].notna()
        & human_events["timestamp_utc"].notna()
    ].copy()

    if usable.empty:
        return usable, pd.DataFrame()

    usable = usable.sort_values(["session_id", "timestamp_utc", "event_id"])
    sessions = usable.groupby("session_id").agg(
        visitor_id=("visitor_id", "first"),
        session_start=("timestamp_utc", "min"),
        event_count=("event_id", "count"),
        page_view_events=("event_type", lambda s: int((s == "page_view").sum())),
        distinct_pages=("page_url", "nunique"),
        traffic_source=("traffic_source", "first"),
        source_group=("source_group", "first"),
        device_type=("device_type", "first"),
        landing_page=("page_url", "first"),
        landing_page_type=("page_type", "first"),
    ).reset_index()

    purchase_sessions = (
        usable.assign(is_purchase=usable["event_type"].eq("purchase"))
        .groupby("session_id")["is_purchase"].any()
    )
    sessions["converted"] = sessions["session_id"].map(purchase_sessions).fillna(False)

    # Operational bounce definition for this dataset:
    # a human session is bounced only when its sole event is one page_view.
    # The supplied data has no engagement duration or interaction signal.
    # Counting page_view events alone is incorrect here because most sessions
    # have one page_view followed by product/cart/checkout events.
    sessions["bounce_eligible"] = sessions["page_view_events"].gt(0)
    sessions["bounced"] = (
        sessions["event_count"].eq(1)
        & sessions["page_view_events"].eq(1)
    )

    # Funnel stages are session-level event-presence counts, not necessarily
    # a strictly ordered sequential funnel. Each stage counts sessions containing it.
    return usable, sessions


def main():
    require_files()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    events, pages, sources = load_data()
    events = add_sessions(events)

    total_events = int(len(events))
    bot_events = events[events["is_bot"]]
    human_events = events[~events["is_bot"]]

    usable_human, sessions = build_session_table(human_events)

    total_sessions = int(sessions["session_id"].nunique()) if not sessions.empty else 0
    unique_visitors = int(
        usable_human["visitor_id"].nunique()
    ) if not usable_human.empty else 0
    # Bounce-rate denominator includes human sessions with at least one page_view.
    bounce_eligible_sessions = (
        int(sessions["bounce_eligible"].sum()) if not sessions.empty else 0
    )
    bounced_sessions = int(sessions["bounced"].sum()) if not sessions.empty else 0
    converted_sessions = int(sessions["converted"].sum()) if not sessions.empty else 0

    # Funnel: number of human sessions containing each event type.
    funnel_order = [
        "page_view", "product_view", "add_to_cart", "begin_checkout", "purchase"
    ]
    funnel = []
    if not usable_human.empty:
        stage_counts = (
            usable_human[usable_human["event_type"].isin(funnel_order)]
            .groupby("event_type")["session_id"].nunique()
            .to_dict()
        )
    else:
        stage_counts = {}
    previous_stage_count = None
    for stage in funnel_order:
        count = int(stage_counts.get(stage, 0))
        funnel.append({
            "stage": stage,
            "sessions": count,
            "conversion_from_previous_stage_percent": (
                safe_pct(count, previous_stage_count)
                if previous_stage_count is not None else None
            )
        })
        previous_stage_count = count

    # Top pages are ranked by human page_view events.
    top_pages = (
        human_events[human_events["event_type"].eq("page_view")]
        .groupby(["page_url", "page_type"]).size()
        .reset_index(name="page_views")
        .sort_values(["page_views", "page_url"], ascending=[False, True])
        .head(10)
    )

    # Traffic-source metrics are session based, using the first event's source.
    if not sessions.empty:
        source_kpis = sessions.groupby(["traffic_source", "source_group"]).agg(
            sessions=("session_id", "nunique"),
            visitors=("visitor_id", "nunique"),
            converted_sessions=("converted", "sum")
        ).reset_index()
        source_kpis["conversion_rate_percent"] = (
            100 * source_kpis["converted_sessions"] / source_kpis["sessions"]
        ).round(2)
        source_kpis = source_kpis.sort_values("sessions", ascending=False)
    else:
        source_kpis = pd.DataFrame(columns=[
            "traffic_source", "source_group", "sessions", "visitors",
            "converted_sessions", "conversion_rate_percent"
        ])

    # Page category metrics count human page_view events by page_type.
    category_kpis = (
        human_events[human_events["event_type"].eq("page_view")]
        .groupby("page_type").size()
        .reset_index(name="page_views")
        .sort_values("page_views", ascending=False)
    )

    # Problem area: bounce rate by landing-page type.
    if not sessions.empty:
        # Use the same eligible-session population as the overall bounce rate.
        bounce_sessions = sessions[sessions["bounce_eligible"]].copy()
        problem_area = bounce_sessions.groupby("landing_page_type").agg(
            sessions=("session_id", "nunique"),
            bounced_sessions=("bounced", "sum")
        ).reset_index()
        problem_area["bounce_rate_percent"] = (
            100 * problem_area["bounced_sessions"] / problem_area["sessions"]
        ).round(2)
        problem_area = problem_area.sort_values("bounce_rate_percent", ascending=False)
    else:
        problem_area = pd.DataFrame(columns=[
            "landing_page_type", "sessions", "bounced_sessions", "bounce_rate_percent"
        ])

    invalid_timestamp_events = int(events["timestamp_utc"].isna().sum())
    missing_visitor_events = int(events["visitor_id"].eq("").sum())
    unassigned_session_events = int(events["session_id"].isna().sum())

    kpis = {
        "project": "Website Traffic and User Behaviour Analysis",
        "data_file": "data/clean/raw_events_clean.csv",
        "session_timeout_minutes": SESSION_GAP_MINUTES,
        "assumptions": [
            "All valid timestamps are converted to UTC before sessionisation.",
            "A new session begins after more than 30 minutes of inactivity.",
            "Rows with invalid timestamps or missing visitor IDs are retained in event totals but excluded from session-based KPIs.",
            "Bots are excluded from visitor, session, bounce, conversion, funnel, page, source and device performance KPIs.",
            "Bounce is defined as a human session whose only event is one page_view; sessions with at least one page_view form the bounce-rate denominator. Engagement-time data is unavailable.",
            "Conversion means a human session contains at least one purchase event.",
            "The requested region chart is replaced by traffic-source performance because the supplied data has no region, country or city column.",
            "Category analysis uses page_type from pages_clean.csv."
        ],
        "overview": {
            "total_events_in_cleaned_file": total_events,
            "human_events": int((~events["is_bot"]).sum()),
            "bot_events": int(events["is_bot"].sum()),
            "bot_event_percentage": safe_pct(int(events["is_bot"].sum()), total_events),
            "unique_human_visitors_with_valid_session_timestamps": unique_visitors,
            "human_sessions": total_sessions,
            "sessions_with_page_views_eligible_for_bounce_rate": bounce_eligible_sessions,
            "bounced_sessions": bounced_sessions,
            "bounce_rate_percent": safe_pct(bounced_sessions, bounce_eligible_sessions),
            "converted_sessions": converted_sessions,
            "conversion_rate_percent": safe_pct(converted_sessions, total_sessions),
            "average_events_per_human_session": round(
                float(sessions["event_count"].mean()), 2
            ) if total_sessions else 0.0,
            "invalid_timestamp_events_retained_but_not_sessionised": invalid_timestamp_events,
            "events_with_missing_visitor_id_retained_but_not_sessionised": missing_visitor_events,
            "events_without_session_id": unassigned_session_events
        },
        "conversion_funnel": funnel,
        "top_pages": top_pages.to_dict(orient="records"),
        "traffic_source_performance": source_kpis.to_dict(orient="records"),
        "page_category_performance": category_kpis.to_dict(orient="records"),
        "bounce_rate_by_landing_page_type": problem_area.to_dict(orient="records")
    }

    with open(REPORTS_DIR / "kpis.json", "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=4, ensure_ascii=False)

    # Chart 1: monthly trend - human sessions by month.
    if not sessions.empty:
        monthly = sessions.assign(
            month=sessions["session_start"].dt.to_period("M").astype(str)
        ).groupby("month")["session_id"].nunique().reset_index(name="sessions")
    else:
        monthly = pd.DataFrame(columns=["month", "sessions"])

    plt.figure(figsize=(10, 5))
    plt.plot(monthly["month"], monthly["sessions"], marker="o")
    plt.title("Monthly Website Sessions (Human Traffic)")
    plt.xlabel("Month")
    plt.ylabel("Number of Sessions")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "monthly_trend.png", dpi=150)
    plt.close()

    # Chart 2: requested regional view is not possible from supplied fields.
    # Replacement: human sessions by traffic source, an explicit project KPI.
    plt.figure(figsize=(10, 5))
    if not source_kpis.empty:
        plt.bar(source_kpis["traffic_source"], source_kpis["sessions"])
    plt.title("Website Sessions by Traffic Source")
    plt.xlabel("Traffic Source")
    plt.ylabel("Number of Human Sessions")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "by_traffic_source.png", dpi=150)
    plt.close()

    # Chart 3: page views by page_type category.
    plt.figure(figsize=(10, 5))
    if not category_kpis.empty:
        plt.bar(category_kpis["page_type"], category_kpis["page_views"])
    plt.title("Page Views by Page Category")
    plt.xlabel("Page Category (page_type)")
    plt.ylabel("Number of Human Page Views")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "by_page_category.png", dpi=150)
    plt.close()

    # Chart 4: problem area - bounce rate grouped by the session landing page type.
    plt.figure(figsize=(10, 5))
    if not problem_area.empty:
        plt.bar(problem_area["landing_page_type"], problem_area["bounce_rate_percent"])
    plt.title("Problem Area: Bounce Rate by Landing Page Type")
    plt.xlabel("Landing Page Type")
    plt.ylabel("Bounce Rate (%)")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "problem_area_bounce_rate.png", dpi=150)
    plt.close()

    print("P9 analysis completed.")
    print(f"Events analysed: {total_events}")
    print(f"Human sessions calculated: {total_sessions}")
    print(f"Bot events: {int(events['is_bot'].sum())}")
    print(f"Sessions eligible for bounce rate: {bounce_eligible_sessions}")
    print(f"Bounced sessions: {bounced_sessions}")
    print(f"Bounce rate: {kpis['overview']['bounce_rate_percent']}%")
    print(f"Conversion rate: {kpis['overview']['conversion_rate_percent']}%")
    print(f"KPI JSON: {REPORTS_DIR / 'kpis.json'}")
    print(f"Charts saved in: {CHARTS_DIR}")


if __name__ == "__main__":
    main()
