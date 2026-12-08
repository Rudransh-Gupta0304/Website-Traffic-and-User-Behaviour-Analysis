"""
P6 - Website Traffic and User Behaviour Analysis
Data cleaning script using pandas.

Run from the project root:
    python scripts/clean_data.py

Input:
    data/raw/raw_events.csv
    data/raw/pages.csv
    data/raw/traffic_sources.csv

Output:
    data/clean/raw_events_clean.csv
    data/clean/pages_clean.csv
    data/clean/traffic_sources_clean.csv
    data/clean/raw_events_duplicates.csv
    data/clean/data_quality_log.csv

No original raw file is modified. Duplicate records are separated for review;
records with invalid timestamps are retained with a blank timestamp.
"""

from pathlib import Path
import re
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

EVENTS_IN = RAW_DIR / "raw_events.csv"
PAGES_IN = RAW_DIR / "pages.csv"
SOURCES_IN = RAW_DIR / "traffic_sources.csv"

EVENTS_OUT = CLEAN_DIR / "raw_events_clean.csv"
PAGES_OUT = CLEAN_DIR / "pages_clean.csv"
SOURCES_OUT = CLEAN_DIR / "traffic_sources_clean.csv"
DUPLICATES_OUT = CLEAN_DIR / "raw_events_duplicates.csv"
QUALITY_LOG_OUT = CLEAN_DIR / "data_quality_log.csv"


def clean_text(value):
    """Trim whitespace and return a comparable lowercase representation."""
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalise_page_path(value):
    """Return a normalised website path, or /unknown if it is not a valid path."""
    value = clean_text(value)
    if not value:
        return "/unknown"

    # Dataset values are paths, not full URLs. Reject whitespace and URL schemes.
    if re.search(r"\s", value) or "://" in value:
        return "/unknown"

    if not value.startswith("/"):
        value = "/" + value

    # Remove query strings/fragments for matching page paths.
    value = value.split("?", 1)[0].split("#", 1)[0]
    if not value or value == "":
        return "/"
    return value.rstrip("/") or "/"


def main():
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    # Read all files as strings first so IDs and category values are preserved.
    events = pd.read_csv(EVENTS_IN, dtype="string")
    pages = pd.read_csv(PAGES_IN, dtype="string")
    sources = pd.read_csv(SOURCES_IN, dtype="string")

    required_event_columns = {
        "event_id", "visitor_id", "event_timestamp", "page_url",
        "event_type", "traffic_source", "device_type", "user_agent"
    }
    required_page_columns = {"page_id", "page_url", "page_type"}
    required_source_columns = {"source_id", "source_name", "source_group"}

    for filename, frame, required in [
        ("raw_events.csv", events, required_event_columns),
        ("pages.csv", pages, required_page_columns),
        ("traffic_sources.csv", sources, required_source_columns),
    ]:
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"{filename} is missing required columns: {sorted(missing)}")

    quality_rows = []

    def log(issue, rule, count):
        quality_rows.append({
            "issue": issue,
            "rule_applied": rule,
            "rows_affected": int(count)
        })

    # 1. Duplicate events: preserve first copy; send extra copies to a review file.
    duplicate_mask = events.duplicated(keep="first")
    duplicates = events.loc[duplicate_mask].copy()
    events = events.loc[~duplicate_mask].copy()
    log(
        "Duplicate event rows",
        "Kept the first exact row and saved additional identical rows in raw_events_duplicates.csv.",
        duplicate_mask.sum()
    )

    # 2. Visitor IDs: never invent a real visitor identity.
    visitor_missing = events["visitor_id"].isna() | events["visitor_id"].str.strip().eq("")
    events.loc[visitor_missing, "visitor_id"] = (
        "UNKNOWN_" + events.loc[visitor_missing, "event_id"].fillna("NO_EVENT_ID")
    )
    log(
        "Missing visitor_id",
        "Replaced missing IDs with UNKNOWN_<event_id>; these records must not be merged into a real visitor's sessions.",
        visitor_missing.sum()
    )

    # 3. Timestamps: parse timezone-aware values and normalise valid values to UTC.
    timestamp_original = events["event_timestamp"].copy()
    parsed_timestamps = pd.to_datetime(timestamp_original, errors="coerce", utc=True)
    invalid_timestamp = parsed_timestamps.isna()
    events["event_timestamp"] = parsed_timestamps.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    events.loc[invalid_timestamp, "event_timestamp"] = pd.NA
    log(
        "Invalid or missing event_timestamp",
        "Converted valid timestamps to UTC; retained invalid timestamp rows with a blank timestamp for review.",
        invalid_timestamp.sum()
    )

    # 4. Page paths: standardise paths and mark unusable values.
    original_pages = events["page_url"].copy()
    cleaned_pages = original_pages.map(normalise_page_path)
    invalid_page = original_pages.isna() | original_pages.str.strip().eq("") | (
        original_pages.fillna("").str.contains(r"\s|://", regex=True)
    )
    events["page_url"] = cleaned_pages
    log(
        "Missing or invalid page_url",
        "Normalised valid paths; replaced blank, malformed, or full-URL values with /unknown.",
        invalid_page.sum()
    )

    # 5. Event types: keep known event names; unknown values remain visible as 'unknown'.
    valid_event_types = {
        "page_view", "product_view", "add_to_cart", "begin_checkout", "purchase"
    }
    original_event_type = events["event_type"].copy()
    normal_event_type = original_event_type.fillna("").str.strip().str.lower()
    bad_event_type = ~normal_event_type.isin(valid_event_types)
    events["event_type"] = normal_event_type.where(~bad_event_type, "unknown")
    log(
        "Missing or invalid event_type",
        "Trimmed and lowercased known event types; replaced missing or unrecognised values with unknown.",
        bad_event_type.sum()
    )

    # 6. Traffic sources: standardise known labels; retain other values under Other.
    source_map = {
        "direct": "Direct",
        "organic search": "Organic Search",
        "search": "Organic Search",
        "paid search": "Paid Search",
        "social": "Social",
        "referral": "Referral",
    }
    original_source = events["traffic_source"].copy()
    source_normal = original_source.fillna("").str.strip().str.lower()
    cleaned_source = source_normal.map(source_map).fillna("Other")
    bad_source = original_source.isna() | original_source.str.strip().eq("") | (
        ~source_normal.isin(source_map)
    )
    events["traffic_source"] = cleaned_source
    log(
        "Inconsistent, missing, or unrecognised traffic_source",
        "Mapped known labels to Direct, Organic Search, Paid Search, Social, or Referral; mapped other values to Other.",
        bad_source.sum()
    )

    # 7. Device types: standardise common labels.
    device_map = {
        "desktop": "Desktop",
        "mobile": "Mobile",
        "tablet": "Tablet",
    }
    original_device = events["device_type"].copy()
    device_normal = original_device.fillna("").str.strip().str.lower()
    cleaned_device = device_normal.map(device_map).fillna("Unknown")
    bad_device = original_device.isna() | original_device.str.strip().eq("") | (
        ~device_normal.isin(device_map)
    )
    events["device_type"] = cleaned_device
    log(
        "Missing or invalid device_type",
        "Standardised Desktop, Mobile, and Tablet; mapped missing or unrecognised values to Unknown.",
        bad_device.sum()
    )

    # 8. Bot identification: flag, do not remove.
    user_agent = events["user_agent"].fillna("").str.lower()
    bot_pattern = r"bot|crawler|spider|slurp|headless"
    events["is_bot"] = user_agent.str.contains(bot_pattern, regex=True).astype(bool)
    log(
        "Bot traffic identified",
        "Added is_bot=True when user_agent contains bot, crawler, spider, slurp, or headless; retained all bot rows.",
        events["is_bot"].sum()
    )

    # Ensure reference tables use the same normalised keys.
    pages["page_url"] = pages["page_url"].map(normalise_page_path)
    pages["page_type"] = pages["page_type"].fillna("").str.strip().str.lower()
    pages["page_id"] = pages["page_id"].fillna("").str.strip()

    # Add /unknown to page lookup if cleaning created that path and it is absent.
    if (events["page_url"] == "/unknown").any() and not pages["page_url"].eq("/unknown").any():
        next_number = len(pages) + 1
        pages = pd.concat([
            pages,
            pd.DataFrame([{
                "page_id": f"P{next_number:02d}",
                "page_url": "/unknown",
                "page_type": "unknown"
            }])
        ], ignore_index=True)
        log(
            "Unknown page lookup entry",
            "Added /unknown to pages_clean.csv so unresolved event paths have a reference-table entry.",
            1
        )

    # Standardise source dimension table to match cleaned event source values.
    sources["source_name"] = sources["source_name"].fillna("").str.strip()
    sources["source_group"] = sources["source_group"].fillna("").str.strip()
    sources["source_id"] = sources["source_id"].fillna("").str.strip()

    source_name_map = {
        "direct": ("Direct", "Direct"),
        "organic search": ("Organic Search", "Search"),
        "search": ("Organic Search", "Search"),
        "paid search": ("Paid Search", "Search"),
        "social": ("Social", "Social"),
        "referral": ("Referral", "Referral"),
        "other": ("Other", "Other"),
    }
    sources["source_key"] = sources["source_name"].str.lower()
    sources["source_name"] = sources["source_key"].map(
        lambda x: source_name_map.get(x, ("Other", "Other"))[0]
    )
    sources["source_group"] = sources["source_key"].map(
        lambda x: source_name_map.get(x, ("Other", "Other"))[1]
    )
    sources = sources.drop(columns=["source_key"])
    sources = sources.drop_duplicates(subset=["source_name"], keep="first")

    if events["traffic_source"].eq("Other").any() and not sources["source_name"].eq("Other").any():
        next_number = len(sources) + 1
        sources = pd.concat([
            sources,
            pd.DataFrame([{
                "source_id": f"S{next_number:02d}",
                "source_name": "Other",
                "source_group": "Other"
            }])
        ], ignore_index=True)
        log(
            "Other traffic-source lookup entry",
            "Added Other to traffic_sources_clean.csv so unrecognised event sources have a reference-table entry.",
            1
        )

    # Save outputs. Invalid timestamps and unknown categories remain in the events file.
    events.to_csv(EVENTS_OUT, index=False)
    pages.to_csv(PAGES_OUT, index=False)
    sources.to_csv(SOURCES_OUT, index=False)
    duplicates.to_csv(DUPLICATES_OUT, index=False)
    pd.DataFrame(
        quality_rows,
        columns=["issue", "rule_applied", "rows_affected"]
    ).to_csv(QUALITY_LOG_OUT, index=False)

    print("Data cleaning completed.")
    print(f"Cleaned events: {len(events)} rows")
    print(f"Duplicate rows separated for review: {len(duplicates)}")
    print(f"Cleaned pages: {len(pages)} rows")
    print(f"Cleaned traffic sources: {len(sources)} rows")
    print(f"Quality log: {QUALITY_LOG_OUT}")


if __name__ == "__main__":
    main()
