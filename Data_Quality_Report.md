# Data Quality Report
## Website Traffic and User Behaviour Analysis

### 1. Purpose
This report documents the quality checks and cleaning rules applied to the synthetic website event dataset. It is based on the supplied project files: `data/clean/data_quality_log.csv`, `raw_events_clean.csv`, `pages_clean.csv`, `traffic_sources_clean.csv`, and `sessions_clean.csv`.

### 2. Dataset overview

| Dataset | Rows | Columns | Role |
|---|---:|---:|---|
| `raw_events_clean.csv` | 4,604 | 9 | Cleaned event-level data |
| `pages_clean.csv` | 21 | 3 | Page lookup and page type |
| `traffic_sources_clean.csv` | 6 | 3 | Traffic-source lookup |
| `sessions_clean.csv` | 1,857 | 12 | Python-derived session summary |

The event file contains 4,227 human events and 377 bot events (8.19% of all cleaned event rows). The event file has 4,604 rows after the duplicate-removal process recorded in the quality log.

### 3. Cleaning actions recorded

| Issue | Rule applied | Rows affected |
|---|---|---:|
| Duplicate event rows | Kept the first exact row; extra identical rows saved separately in `raw_events_duplicates.csv` | 46 |
| Missing `visitor_id` | Replaced with `UNKNOWN_<event_id>` so records are not merged into a genuine visitor | 20 |
| Invalid/missing timestamp | Valid timestamps converted to UTC; invalid values retained blank for review | 10 |
| Missing/invalid page URL | Normalised paths; unresolved or malformed values set to `/unknown` | 21 |
| Missing/invalid event type | Known values trimmed/lowercased; missing or unrecognised values set to `unknown` | 10 |
| Inconsistent traffic source | Mapped known labels to standard names; other values set to `Other` | 17 |
| Missing/invalid device type | Standardised to Desktop, Mobile or Tablet; unresolved values set to `Unknown` | 10 |
| Bot traffic | Flagged using user-agent terms including bot, crawler, spider, slurp and headless; bot rows retained | 377 |
| Unknown page lookup | Added `/unknown` to the page lookup | 1 |
| Other source lookup | Added `Other` to the traffic-source lookup | 1 |

### 4. Validation checks on the supplied cleaned files

- Event rows: 4,604.
- Bot rows: 377; human rows: 4,227.
- Timestamp parsing: 4,594 valid timestamps and 10 invalid timestamps.
- `visitor_id`: 20 values use the synthetic `UNKNOWN_` prefix; there are no null visitor IDs in the cleaned CSV.
- Event IDs: no duplicate event IDs were found in the cleaned event file.
- Exact duplicate rows: none remain in the cleaned event file.
- Session summary: 1,857 rows, with no null values in its 12 listed columns.

### 5. Important interpretation and limitations

**Synthetic visitor IDs:** The cleaning log states that 20 missing visitor IDs were replaced with `UNKNOWN_<event_id>`. These are placeholders, not genuine identified visitors. They must not be interpreted as real people or combined into a single visitor. The supplied `sessions_clean.csv` includes these placeholder IDs. Therefore, the session count of 1,857 is the count in the supplied session summary; the treatment of placeholder IDs must remain explicit when reproducing session KPIs in another tool.

**Invalid timestamps:** Ten event rows have invalid or missing timestamps. They remain in event totals but cannot be assigned reliably to time-ordered sessions.

**Bots:** Bot rows remain in the cleaned event file for traceability. Human-behaviour KPIs exclude rows flagged as bots.

**Synthetic data:** The dataset is generated for an academic project and does not represent real website users or actual commercial activity.

**Geography:** The supplied data does not include country, city or region fields. Traffic-source analysis is used instead of a geographic breakdown.

**Engagement:** Engagement-time data is unavailable, so time-on-site or engagement-duration conclusions cannot be made.

### 6. Session and KPI definitions used by the project

- Session timeout: a new session begins after **more than 30 minutes** of inactivity.
- Timestamps: valid timestamps are normalised to UTC before sessionisation.
- Bounce: a human session whose only event is exactly one `page_view`; the denominator includes sessions with at least one `page_view`.
- Conversion: a human session containing at least one `purchase` event.
- Funnel: counts represent sessions containing each event type; they do not, by themselves, prove that stages occurred in chronological sequence.

### 7. Conclusion
The supplied cleaned files have consistent row counts and the recorded cleaning operations are traceable through `data_quality_log.csv`. The key caveats to carry into reporting are the 20 synthetic visitor placeholders, 10 invalid timestamps, bot exclusion, and the absence of geographic and engagement-time fields. These caveats should be retained in the README, final insights and SQL validation.
