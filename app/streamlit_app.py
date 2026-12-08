import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

st.set_page_config(
    page_title="Website Traffic Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Visual styling only — no changes to the analytics calculations.
st.markdown("""
<style>
    .stApp {
        background: radial-gradient(circle at 12% 0%, #17243a 0%, #101522 38%, #0b1020 100%);
    }
    [data-testid="stHeader"] { background: rgba(0,0,0,0); }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #151f32 0%, #101827 100%);
        border-right: 1px solid rgba(148, 163, 184, .18);
    }
    .hero {
        padding: 1.45rem 1.7rem;
        border: 1px solid rgba(125, 170, 255, .28);
        border-radius: 18px;
        background: linear-gradient(115deg, rgba(37, 99, 235, .25), rgba(14, 165, 233, .09));
        margin: .2rem 0 1.2rem 0;
    }
    .hero-kicker {
        color: #8fc5ff;
        font-size: .78rem;
        font-weight: 700;
        letter-spacing: .14em;
        text-transform: uppercase;
        margin-bottom: .35rem;
    }
    .hero h1 { margin: 0; font-size: 2rem; color: #f8fafc; }
    .hero p { color: #cbd5e1; margin: .45rem 0 0 0; }
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(30, 41, 59, .92), rgba(15, 23, 42, .92));
        border: 1px solid rgba(148, 163, 184, .2);
        padding: 1rem 1.1rem;
        border-radius: 15px;
        box-shadow: 0 8px 24px rgba(0,0,0,.16);
    }
    div[data-testid="stMetricLabel"] { color: #a9c7ed; }
    div[data-testid="stMetricValue"] { color: #f8fafc; }
    div[data-testid="stTabs"] button { font-weight: 650; }
    div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] {
        border-radius: 14px;
        overflow: hidden;
    }
    .section-note { color: #9fb2ca; font-size: .9rem; margin-top: -.55rem; }
    .source-note { color: #91a4bc; font-size: .78rem; }

    /* Sidebar filter styling */
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.2rem; }
    [data-testid="stSidebar"] h2 {
        color: #eaf2ff; font-size: 1.12rem; letter-spacing: .01em;
        padding-bottom: .55rem; border-bottom: 1px solid rgba(125,170,255,.22);
    }
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #b9d5f5; font-weight: 650; font-size: .88rem;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background: linear-gradient(135deg, #1b2b43, #172338);
        border: 1px solid #365274; border-radius: 11px;
    }
    /* Streamlit/BaseWeb multiselect chips: override the default red/orange */
    [data-testid="stSidebar"] [data-baseweb="tag"],
    [data-testid="stSidebar"] div[data-baseweb="tag"],
    [data-testid="stSidebar"] span[data-baseweb="tag"] {
        background: #245b91 !important;
        border: 1px solid #55b8ff !important;
        color: #f5faff !important;
        border-radius: 8px !important;
        box-shadow: 0 2px 8px rgba(36, 91, 145, .22);
    }
    [data-testid="stSidebar"] [data-baseweb="tag"] span,
    [data-testid="stSidebar"] [data-baseweb="tag"] svg {
        color: #f5faff !important;
        fill: #f5faff !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] > div:focus-within,
    [data-testid="stSidebar"] [data-testid="stDateInput"] input:focus {
        border-color: #55b8ff !important;
        box-shadow: 0 0 0 2px rgba(85,184,255,.18) !important;
    }
    [data-testid="stSidebar"] [data-testid="stDateInput"] input {
        background: #1b2b43; color: #f5faff;
        border: 1px solid #365274; border-radius: 10px;
    }
    [data-testid="stSidebar"] hr { border-color: rgba(125,170,255,.2); }
    .filter-hint {
        color: #91abc9; font-size: .78rem; line-height: 1.45;
        padding: .55rem .7rem; background: rgba(47,111,170,.13);
        border-left: 3px solid #4da3e8; border-radius: 7px; margin-bottom: 1rem;
    }
    .chart-shell {
        background: linear-gradient(145deg, rgba(24,36,57,.9), rgba(15,23,39,.94));
        border: 1px solid rgba(117,167,225,.23);
        border-radius: 17px; padding: .85rem 1rem .4rem 1rem;
        margin: .2rem 0 1.1rem 0;
        box-shadow: 0 10px 28px rgba(0,0,0,.14);
    }
    .chart-kicker {
        color: #7fc4ff; text-transform: uppercase; letter-spacing: .12em;
        font-size: .68rem; font-weight: 750; margin-bottom: .15rem;
    }
    .chart-title {
        color: #f2f7ff; font-size: 1.15rem; font-weight: 720;
        margin-bottom: .3rem;
    }
    div[data-testid="stMetric"] {
        border-top: 3px solid #4da3e8;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="hero-kicker">Web analytics · Live filtered view</div>
  <h1>Website Traffic &amp; User Behaviour</h1>
  <p>Understand acquisition, engagement and conversion performance in one place.</p>
</div>
""", unsafe_allow_html=True)

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data" / "clean"
EVENTS_FILE = DATA_DIR / "raw_events_clean.csv"
PAGES_FILE = DATA_DIR / "pages_clean.csv"
SOURCES_FILE = DATA_DIR / "traffic_sources_clean.csv"
st.markdown("<div class=\"source-note\">DATA SOURCE&nbsp;&nbsp;·&nbsp;&nbsp; data/clean/raw_events_clean.csv</div>", unsafe_allow_html=True)


@st.cache_data
def load_data():
    return (
        pd.read_csv(EVENTS_FILE),
        pd.read_csv(PAGES_FILE),
        pd.read_csv(SOURCES_FILE),
    )


try:
    events, pages, sources = load_data()

    required = {
        "visitor_id", "event_timestamp", "page_url", "event_type",
        "traffic_source", "device_type", "is_bot"
    }
    missing = required - set(events.columns)
    if missing:
        st.error("Missing events columns: " + ", ".join(sorted(missing)))
        st.stop()

    if not {"page_url", "page_type"}.issubset(pages.columns):
        st.error("pages_clean.csv must contain page_url and page_type.")
        st.stop()
    if not {"source_name", "source_group"}.issubset(sources.columns):
        st.error("traffic_sources_clean.csv must contain source_name and source_group.")
        st.stop()

    # Clean timestamps and exclude bot traffic
    events["event_timestamp"] = pd.to_datetime(
        events["event_timestamp"], utc=True, errors="coerce"
    )
    events = events.dropna(subset=["event_timestamp"]).copy()

    bot_flags = events["is_bot"].astype(str).str.strip().str.lower().isin(
        ["true", "1", "yes", "y"]
    )
    events = events.loc[~bot_flags].copy()

    if events.empty:
        st.warning("No valid human events are available.")
        st.stop()

    # Create sessions BEFORE applying dashboard filters
    events = events.sort_values(["visitor_id", "event_timestamp"]).copy()
    events["time_gap"] = events.groupby("visitor_id")["event_timestamp"].diff()
    events["new_session"] = (
        events["time_gap"].isna()
        | (events["time_gap"] > pd.Timedelta(minutes=30))
    )
    events["session_number"] = events.groupby("visitor_id")["new_session"].cumsum()
    events["session_id"] = (
        events["visitor_id"].astype(str) + "_" + events["session_number"].astype(str)
    )

    # Add page and traffic-source lookup information
    events = events.merge(
        pages[["page_url", "page_type"]].drop_duplicates("page_url"),
        on="page_url", how="left"
    )
    events = events.merge(
        sources[["source_name", "source_group"]].drop_duplicates("source_name"),
        left_on="traffic_source", right_on="source_name", how="left"
    )

    # Sidebar filters
    st.sidebar.markdown("## ◈ Explore Your Traffic")
    st.sidebar.markdown(
        '<div class="filter-hint">Build a visitor segment using the controls below. '
        'Every chart and KPI updates with your selection.</div>',
        unsafe_allow_html=True
    )
    st.sidebar.markdown("**01 · TIME PERIOD**")
    min_date = events["event_timestamp"].min().date()
    max_date = events["event_timestamp"].max().date()

    selected_dates = st.sidebar.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    st.sidebar.markdown("---")
    st.sidebar.markdown("**02 · ACQUISITION**")
    selected_sources = st.sidebar.multiselect(
        "Traffic Source",
        sorted(events["traffic_source"].dropna().unique().tolist()),
        default=sorted(events["traffic_source"].dropna().unique().tolist())
    )
    st.sidebar.markdown("---")
    st.sidebar.markdown("**03 · AUDIENCE & BEHAVIOUR**")
    selected_devices = st.sidebar.multiselect(
        "Device Type",
        sorted(events["device_type"].dropna().unique().tolist()),
        default=sorted(events["device_type"].dropna().unique().tolist())
    )
    selected_event_types = st.sidebar.multiselect(
        "Event Type",
        sorted(events["event_type"].dropna().unique().tolist()),
        default=sorted(events["event_type"].dropna().unique().tolist())
    )
    selected_page_types = st.sidebar.multiselect(
        "Page Type",
        sorted(events["page_type"].dropna().unique().tolist()),
        default=sorted(events["page_type"].dropna().unique().tolist())
    )

    if isinstance(selected_dates, (tuple, list)):
        if len(selected_dates) == 2:
            start_date, end_date = selected_dates
        elif len(selected_dates) == 1:
            start_date = end_date = selected_dates[0]
        else:
            start_date, end_date = min_date, max_date
    else:
        start_date = end_date = selected_dates

    filtered_events = events.loc[
        events["event_timestamp"].dt.date.between(start_date, end_date)
        & events["traffic_source"].isin(selected_sources)
        & events["device_type"].isin(selected_devices)
        & events["event_type"].isin(selected_event_types)
        & events["page_type"].isin(selected_page_types)
    ].copy()

    st.subheader("📋 Filtered Dataset")
    left_info, right_info = st.columns([3, 1])
    left_info.caption(f"{len(filtered_events):,} events match the current filters.")
    csv_data = filtered_events.drop(columns=["source_name"], errors="ignore").to_csv(index=False).encode("utf-8")
    right_info.download_button(
        "⬇️ Download filtered CSV",
        data=csv_data,
        file_name="website_traffic_filtered.csv",
        mime="text/csv",
        use_container_width=True
    )
    with st.expander("Preview filtered event data", expanded=False):
        st.dataframe(
            filtered_events.drop(columns=["source_name"], errors="ignore").head(20),
            use_container_width=True,
            hide_index=True
        )

    # Filters select the cohort of sessions. KPI calculations then use
    # the complete event history for those sessions, avoiding false bounces
    # caused by filtering out events within a session.
    selected_session_ids = filtered_events["session_id"].unique()
    session_events = events.loc[events["session_id"].isin(selected_session_ids)].copy()

    total_sessions = session_events["session_id"].nunique()
    total_visitors = session_events["visitor_id"].nunique()

    session_stats = session_events.groupby("session_id").agg(
        total_events=("event_type", "size"),
        pageviews=("event_type", lambda values: (values == "page_view").sum())
    )
    eligible_sessions = int((session_stats["pageviews"] > 0).sum())
    bounced_sessions = int((
        (session_stats["total_events"] == 1)
        & (session_stats["pageviews"] == 1)
    ).sum())
    bounce_rate = (
        bounced_sessions / eligible_sessions * 100
        if eligible_sessions else 0.0
    )

    converted_sessions = session_events.loc[
        session_events["event_type"] == "purchase", "session_id"
    ].nunique()
    conversion_rate = (
        converted_sessions / total_sessions * 100
        if total_sessions else 0.0
    )

    # Display exactly ONE KPI row
    st.subheader("📈 Key Performance Indicators")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Human Sessions", f"{total_sessions:,}")
    col2.metric("Unique Visitors", f"{total_visitors:,}")
    col3.metric("Bounce Rate", f"{bounce_rate:.2f}%")
    col4.metric("Conversion Rate", f"{conversion_rate:.2f}%")

    # Three filter-responsive charts — Matplotlib rendering for reliable visible bars.
    # Aggregations and filter logic are unchanged.
    st.subheader("◈ Traffic Intelligence")
    st.markdown(
        '<div class="section-note">Interactive filters · Clear values · All views respond to the sidebar selections.</div>',
        unsafe_allow_html=True
    )

    chart_bg = "#172338"
    text_color = "#c4d7ee"
    grid_color = "#344861"

    def style_axis(ax, ylabel):
        ax.set_facecolor(chart_bg)
        ax.figure.set_facecolor(chart_bg)
        ax.tick_params(axis="x", colors=text_color, labelsize=10)
        ax.tick_params(axis="y", colors=text_color, labelsize=10)
        ax.xaxis.label.set_color(text_color)
        ax.yaxis.label.set_color(text_color)
        ax.set_ylabel(ylabel, color=text_color, fontweight="bold")
        ax.grid(axis="y", color=grid_color, linewidth=0.8, alpha=0.8)
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_color(grid_color)

    def show_chart(fig):
        fig.tight_layout(pad=2)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    if not filtered_events.empty:
        monthly = filtered_events.copy()
        monthly["month"] = monthly["event_timestamp"].dt.strftime("%Y-%m")
        monthly_data = (
            monthly.groupby("month")["session_id"].nunique()
            .reset_index(name="sessions").sort_values("month")
        )
        fig, ax = plt.subplots(figsize=(11, 3.8))
        ax.plot(
            monthly_data["month"], monthly_data["sessions"],
            color="#62b6ff", linewidth=3, marker="o", markersize=8,
            markerfacecolor="#b7e2ff", markeredgecolor="#278be0", markeredgewidth=2
        )
        ax.fill_between(
            range(len(monthly_data)), monthly_data["sessions"].astype(float),
            color="#62b6ff", alpha=0.10
        )
        ax.set_xticks(range(len(monthly_data)))
        ax.set_xticklabels(monthly_data["month"], rotation=0)
        ax.set_xlabel("Month", color=text_color, fontweight="bold")
        ax.set_ylim(bottom=0)
        style_axis(ax, "Sessions")
        ax.set_title("Monthly Sessions", loc="left", color="#f2f7ff", pad=14, fontweight="bold")
        show_chart(fig)
    else:
        st.info("No data for Monthly Sessions with the selected filters.")

    if not filtered_events.empty:
        source_data = (
            filtered_events.groupby("traffic_source")["session_id"].nunique()
            .reset_index(name="sessions").sort_values("sessions", ascending=False)
        )
        fig, ax = plt.subplots(figsize=(11, 3.8))
        bars = ax.bar(
            source_data["traffic_source"].astype(str), source_data["sessions"],
            color="#55b8ff", edgecolor="#9bd8ff", linewidth=0.8, width=0.62, zorder=3
        )
        ax.bar_label(bars, padding=4, color="#eaf5ff", fontsize=9, fontweight="bold")
        ax.set_xlabel("Traffic Source", color=text_color, fontweight="bold")
        ax.set_ylim(bottom=0)
        style_axis(ax, "Sessions")
        ax.set_title("Sessions by Traffic Source", loc="left", color="#f2f7ff", pad=14, fontweight="bold")
        show_chart(fig)
    else:
        st.info("No data for Sessions by Traffic Source.")

    page_views = filtered_events.loc[filtered_events["event_type"] == "page_view"]
    if not page_views.empty:
        page_data = (
            page_views.groupby("page_type").size()
            .reset_index(name="page_views").sort_values("page_views", ascending=False)
        )
        fig, ax = plt.subplots(figsize=(11, 3.8))
        bars = ax.bar(
            page_data["page_type"].astype(str), page_data["page_views"],
            color="#39d6bd", edgecolor="#9af3e5", linewidth=0.8, width=0.62, zorder=3
        )
        ax.bar_label(bars, padding=4, color="#eafffb", fontsize=9, fontweight="bold")
        ax.set_xlabel("Page Type", color=text_color, fontweight="bold")
        ax.set_ylim(bottom=0)
        style_axis(ax, "Page Views")
        ax.set_title("Page Views by Page Type", loc="left", color="#f2f7ff", pad=14, fontweight="bold")
        show_chart(fig)
    else:
        st.info("No page views for the selected filters.")

    with st.expander("ℹ️ KPI definitions & methodology"):
        st.write(
            "A new session starts after more than 30 minutes of inactivity. "
            "Bounce rate is the percentage of sessions with exactly one page_view "
            "among sessions containing at least one page_view. Conversion rate is "
            "the percentage of sessions containing at least one purchase event."
        )
    st.caption("Built with Streamlit · Website Traffic & User Behaviour Analysis")

except FileNotFoundError as error:
    st.error(f"Dataset file not found: {error}")
except pd.errors.EmptyDataError:
    st.error("One of the cleaned CSV files is empty.")
except Exception as error:
    st.error(f"Dashboard could not be loaded: {error}")
