# P2 – Project Objectives
## Website Traffic and User Behaviour Analysis

### 1. Project objective
The primary objective of this project is to analyse website event data to understand traffic patterns, visitor behaviour, page performance and conversion activity. The project converts raw event records into cleaned, structured data and presents useful metrics through Python analysis, SQLite queries, a Streamlit dashboard and a Power BI report.

### 2. Specific objectives
1. **Prepare website event data:** inspect the supplied event, page and traffic-source datasets and identify missing, duplicate, inconsistent and invalid records.
2. **Clean and standardise data:** remove duplicate event rows, standardise categorical values, handle missing page/source/device values and flag likely bot traffic.
3. **Prepare behavioural sessions:** convert valid timestamps to UTC and group human events into sessions using a 30-minute inactivity threshold.
4. **Design a structured database:** load the prepared data into SQLite and organise analytical data using a fact-and-dimension star schema.
5. **Query the database:** execute SQL queries to retrieve event totals, session metrics, bounce behaviour, conversions and other project measures.
6. **Measure website performance:** calculate traffic, visitor, session, page-view, bounce, conversion and funnel-related metrics.
7. **Identify patterns and problem areas:** compare traffic sources and page categories and examine bounce rates by landing-page type.
8. **Build interactive reporting:** present the analysis through a Streamlit dashboard and a Power BI report.
9. **Document the work:** provide a data-quality report, final insights summary, ER diagram and project README.

### 3. Expected outcomes
- Reusable cleaned datasets and a documented data-quality process.
- A SQLite database with query outputs.
- A reproducible Python analysis notebook and KPI/chart outputs.
- Interactive Streamlit and Power BI reporting.
- Documentation that explains the methodology, assumptions, database structure and findings.

### 4. Project boundaries and analytical assumptions
- The project analyses the supplied dataset; it does not connect to a live website or collect real-time visitor activity.
- Bot-flagged records are excluded from human-behaviour performance metrics.
- A new session begins when the gap between consecutive events for a visitor is **more than 30 minutes**.
- Valid timestamps are converted to UTC. Invalid timestamps are retained in event totals but cannot be assigned to timestamp-based sessions.
- Bounce is defined operationally as a session containing exactly one `page_view` event; only sessions with at least one page view are eligible for the bounce-rate denominator.
- Conversion means a human session contains at least one `purchase` event.
- Funnel counts represent sessions containing each event type; they do not by themselves prove that every stage occurred in sequence.
- The supplied data has no geographic field, so traffic-source analysis is used instead of a regional breakdown.
- Engagement-time data is not available, so engagement duration is not calculated.

### 5. Success criteria
The project objectives are considered achieved when the cleaned data, database, analytical outputs and dashboards can be reproduced from the project files, the key assumptions are documented, and the reports present consistent interpretations of the available dataset.
