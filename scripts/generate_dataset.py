import csv
import random
from pathlib import Path
from datetime import datetime, timedelta, timezone

# Reproducible synthetic website analytics data
SEED = 42
random.seed(SEED)

ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT_DIR / "data" / "raw"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TOTAL_SESSIONS = 2000
TOTAL_VISITORS = 600
BOT_SESSION_COUNT = int(TOTAL_SESSIONS * 0.08)

PAGES = [
    ("/", "home"),
    ("/about", "information"),
    ("/contact", "information"),
    ("/products", "category"),
    ("/products/electronics", "category"),
    ("/products/fashion", "category"),
    ("/products/shoes", "category"),
    ("/product/101", "product"),
    ("/product/102", "product"),
    ("/product/103", "product"),
    ("/product/104", "product"),
    ("/product/105", "product"),
    ("/cart", "cart"),
    ("/checkout", "checkout"),
    ("/payment", "checkout"),
    ("/confirmation", "conversion"),
    ("/blog", "content"),
    ("/blog/article-1", "content"),
    ("/blog/article-2", "content"),
    ("/search", "search"),
]

SOURCES = [
    ("S01", "Direct", "Direct"),
    ("S02", "Organic Search", "Search"),
    ("S03", "Paid Search", "Search"),
    ("S04", "Social", "Social"),
    ("S05", "Referral", "Referral"),
]

EVENT_PAGES = {
    "page_view": ["/", "/products", "/blog", "/search"],
    "product_view": ["/product/101", "/product/102", "/product/103",
                     "/product/104", "/product/105"],
    "add_to_cart": ["/cart"],
    "begin_checkout": ["/checkout"],
    "purchase": ["/confirmation"],
}

NORMAL_AGENTS = [
    "Chrome/Windows", "Firefox/Linux", "Safari/Mac",
    "Chrome/Android", "Safari/iPhone"
]
BOT_AGENTS = ["Googlebot", "Bingbot", "HeadlessChrome Bot"]
TIMEZONE_OFFSETS_MINUTES = [-480, -300, 0, 60, 330, 480]


def write_csv(filename, rows, fieldnames=None):
    if not rows:
        return
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
    with (OUTPUT_DIR / filename).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def make_dimension_tables():
    pages = [
        {"page_id": f"P{i:02d}", "page_url": url, "page_type": page_type}
        for i, (url, page_type) in enumerate(PAGES, start=1)
    ]
    sources = [
        {"source_id": sid, "source_name": name, "source_group": group}
        for sid, name, group in SOURCES
    ]
    write_csv("pages.csv", pages)
    write_csv("traffic_sources.csv", sources)


def generate_events():
    visitors = [f"V{i:04d}" for i in range(1, TOTAL_VISITORS + 1)]
    bot_visitors = [f"BOT{i:04d}" for i in range(1, 41)]
    source_names = [source[1] for source in SOURCES]
    devices = ["Desktop", "Mobile", "Tablet"]

    events = []
    last_event_time = {}
    start_date = datetime(2026, 1, 1, tzinfo=timezone.utc)

    for session_number in range(1, TOTAL_SESSIONS + 1):
        is_bot = session_number <= BOT_SESSION_COUNT
        visitor_id = (
            random.choice(bot_visitors) if is_bot else random.choice(visitors)
        )

        session_start = start_date + timedelta(
            days=random.randint(0, 59),
            minutes=random.randint(0, 1439)
        )

        if visitor_id in last_event_time:
            session_start = max(
                session_start,
                last_event_time[visitor_id] +
                timedelta(minutes=random.randint(45, 180))
            )

        offset = random.choice(TIMEZONE_OFFSETS_MINUTES)
        local_timezone = timezone(timedelta(minutes=offset))
        traffic_source = random.choice(source_names)
        device = random.choice(devices)
        user_agent = random.choice(BOT_AGENTS if is_bot else NORMAL_AGENTS)

        # Funnel stage: 0=landing only, 1=product view, 2=cart,
        # 3=checkout, 4=purchase.
        stage = random.choices(
            [0, 1, 2, 3, 4], weights=[25, 30, 20, 15, 10]
        )[0]

        # Some sessions intentionally contain only one page-view event.
        single_page = random.random() < 0.15
        sequence = ["page_view"]

        if not single_page:
            if stage >= 1:
                sequence.append("product_view")
            if stage >= 2:
                sequence.append("add_to_cart")
            if stage >= 3:
                sequence.append("begin_checkout")
            if stage >= 4:
                sequence.append("purchase")

        current_time = session_start
        for event_type in sequence:
            current_time += timedelta(seconds=random.randint(5, 180))
            page_url = random.choice(EVENT_PAGES[event_type])
            events.append({
                "event_id": f"E{len(events) + 1:07d}",
                "visitor_id": visitor_id,
                "event_timestamp": current_time.astimezone(local_timezone).isoformat(),
                "page_url": page_url,
                "event_type": event_type,
                "traffic_source": traffic_source,
                "device_type": device,
                "user_agent": user_agent,
            })

        last_event_time[visitor_id] = current_time

    return events


def inject_quality_issues(events):
    # Exact duplicate rows: preserve the original event_id to make duplicates detectable.
    duplicate_count = max(1, len(events) // 100)
    events.extend(row.copy() for row in random.sample(events, duplicate_count))

    # Inject missing values.
    for index in random.sample(range(len(events)), 20):
        events[index]["visitor_id"] = ""
    for index in random.sample(range(len(events)), 20):
        events[index]["page_url"] = ""

    # Inject invalid timestamps.
    for index in random.sample(range(len(events)), 10):
        events[index]["event_timestamp"] = "INVALID_DATE"

    # Inject inconsistent traffic-source labels.
    inconsistent_sources = [
        "organic_search", "Organic", " ORGANIC SEARCH ",
        "direct", "SOCIAL MEDIA"
    ]
    for index in random.sample(range(len(events)), 30):
        events[index]["traffic_source"] = random.choice(inconsistent_sources)

    # Inject invalid categorical values.
    for index in random.sample(range(len(events)), 10):
        events[index]["event_type"] = "UNKNOWN_EVENT"
    for index in random.sample(range(len(events)), 10):
        events[index]["device_type"] = "UNKNOWN_DEVICE"

    # Inject an invalid URL.
    events[0]["page_url"] = "ht!tp://invalid-url"
    return events


def main():
    make_dimension_tables()
    events = inject_quality_issues(generate_events())
    write_csv("raw_events.csv", events)

    print("Synthetic dataset generated.")
    print(f"Random seed: {SEED}")
    print(f"Planned sessions: {TOTAL_SESSIONS}")
    print(f"Bot sessions: {BOT_SESSION_COUNT} ({BOT_SESSION_COUNT / TOTAL_SESSIONS:.0%})")
    print(f"Raw event rows (including injected duplicates): {len(events)}")
    print(f"Pages: {len(PAGES)}")
    print(f"Traffic sources: {len(SOURCES)}")
    print(f"Output folder: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
