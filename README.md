# Website Traffic and User Behaviour Analysis

Synthetic academic project structure for the ABES B.Tech Data Analytics project.

## Project tools
- Excel: initial inspection and basic analysis
- Python: data cleaning, quality checks, sessionisation and exploratory analysis
- Oracle SQL: database tables, bounce-rate queries and conversion-funnel analysis
- Power BI: interactive dashboard, slicers and drill-down

## Folder structure
- `data/raw/`: generated source CSV files; keep these unchanged
- `data/processed/`: cleaned and transformed data
- `scripts/`: Python scripts
- `notebooks/`: exploratory analysis notebooks
- `sql/`: Oracle SQL DDL, loading scripts, queries and views
- `powerbi/`: Power BI project and exported dashboard files
- `reports/`: data-quality report, insights and final documentation

## Generate the synthetic dataset
From the project root, run:

```bash
python scripts/generate_dataset.py
```

The script uses a fixed random seed (`42`) and writes:
- `data/raw/raw_events.csv`
- `data/raw/pages.csv`
- `data/raw/traffic_sources.csv`

The raw event file intentionally contains data-quality issues, including duplicate rows,
missing values, invalid timestamps, inconsistent traffic-source labels, invalid
categorical values, bot user agents, single-page sessions and mixed UTC offsets.

## Important modelling notes
- Raw events do not contain a session ID. Python must derive sessions using visitor ID,
  timestamp ordering and a 30-minute inactivity threshold.
- Timestamps include UTC offsets. Normalise them to UTC before sessionisation.
- Bot sessions are labelled through the `user_agent` field. Define and document the
  bot-filtering rule before calculating human-traffic KPIs.
- Funnel events are represented by `page_view`, `product_view`, `add_to_cart`,
  `begin_checkout` and `purchase`.
- The dataset is synthetic and does not represent real users or actual website activity.





# Website Traffic and User Behaviour Analysis

A B.Tech Data Analytics project that analyses synthetic website event data using Python, Excel, SQLite, Streamlit and Power BI. Oracle SQL implementation is documented separately and is scheduled as the final project task.

> **Dataset note:** The supplied dataset is synthetic. It does not represent real users or actual website activity.

## 1. Project objectives

- Clean and validate raw website event data.
- Identify bot traffic and standardise event attributes.
- Derive visitor sessions using a 30-minute inactivity rule.
- Calculate traffic, page, bounce, conversion and funnel KPIs.
- Present analysis through Python charts, Streamlit and Power BI.
- Prepare SQL-based validation and database analysis as the final phase.

## 2. Technology stack

- Python: pandas and matplotlib for cleaning and analysis.
- Jupyter Notebook: exploratory analysis and P10 work.
- SQLite: local database loading and query outputs.
- Streamlit: interactive web dashboard.
- Power BI: data model, report pages, slicers and drill-through.
- Oracle SQL: planned final database implementation.

## 3. Repository structure

```text
website_traffic_analysis/
├── app/
│   └── streamlit_app.py
├── data/
│   ├── raw/
│   ├── clean/
│   │   ├── raw_events_clean.csv
│   │   ├── pages_clean.csv
│   │   ├── traffic_sources_clean.csv
│   │   ├── sessions_clean.csv
│   │   ├── raw_events_duplicates.csv
│   │   └── data_quality_log.csv
│   └── processed/
├── notebooks/
│   └── website_traffic_analysis_P10.ipynb
├── powerbi/
│   └── hcl.pbix
├── reports/
│   ├── kpis.json
│   ├── charts/
│   └── sql_results/
├── scripts/
│   ├── generate_dataset.py
│   ├── clean_data.py
│   ├── analyze_traffic.py
│   └── load_and_query.py
├── sql/
│   ├── schema.sql
│   ├── schema_sqlite.sql
│   ├── queries.sql
│   └── Oracle_SQL_Scripts.sql\n│   └── Oracle_Submission_Queries_Q1-Q7.sql
└── README.md
```

## 4. Dataset files

| File | Description |
|---|---|
| `data/raw/raw_events.csv` | Generated raw event records |
| `data/raw/pages.csv` | Raw page lookup |
| `data/raw/traffic_sources.csv` | Raw traffic-source lookup |
| `data/clean/raw_events_clean.csv` | Cleaned event-level dataset |
| `data/clean/pages_clean.csv` | Cleaned page lookup with page type |
| `data/clean/traffic_sources_clean.csv` | Cleaned traffic-source lookup |
| `data/clean/sessions_clean.csv` | Python-derived session summary |
| `data/clean/raw_events_duplicates.csv` | Extra exact duplicate rows removed during cleaning |
| `data/clean/data_quality_log.csv` | Recorded cleaning rules and affected row counts |

The raw files should be kept unchanged. The cleaning script writes cleaned outputs under `data/clean/`.

## 5. Environment setup

Use Python 3.10+ if available. From the project root:

```bash
python -m venv .venv
```

Activate the environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

Install the main packages:

```bash
pip install pandas matplotlib streamlit jupyter
```

If the scripts use additional packages, install them when prompted by the relevant import errors.

## 6. Running the project

Run commands from the project root folder.

### Generate the synthetic dataset

```bash
python scripts/generate_dataset.py
```

The generator uses a fixed random seed (`42`) and writes the raw CSV files under `data/raw/`.

### Clean the data

```bash
python scripts/clean_data.py
```

This produces the cleaned CSV files and the data-quality log under `data/clean/`.

### Run Python KPI analysis

```bash
python scripts/analyze_traffic.py
```

Expected outputs include `reports/kpis.json` and chart images under `reports/charts/`.

### Oracle SQL submission queries

The Oracle scripts are in `sql/Oracle_SQL_Scripts.sql` and
`sql/Oracle_Submission_Queries_Q1-Q7.sql`. Run the full Oracle script in order:
create/import the tables, build `SESSIONISED_EVENTS` and `SESSION_SUMMARY`,
then execute Q1-Q7. The expected values in SQL comments are reference values
from the supplied cleaned dataset, not evidence of a live Oracle execution.

### Run SQLite loading and queries

```bash
python scripts/load_and_query.py
```

The script creates/updates the local SQLite database and exports query results under `reports/sql_results/`. Review the script before rerunning if you need to preserve an existing database state.

### Run the Streamlit dashboard

```bash
streamlit run app/streamlit_app.py
```

Open the local URL printed in the terminal.

### Open the Power BI report

Open `powerbi/hcl.pbix` using Power BI Desktop. The report contains the project's report pages and drill-through analysis.

### Jupyter notebook

Open `notebooks/website_traffic_analysis_P10.ipynb` in VS Code or Jupyter and run the notebook cells in order. Confirm the expected input paths before running from a different working directory.

## 7. KPI definitions and modelling assumptions

- Timestamps with valid values are normalised to UTC before sessionisation.
- A new session begins when the gap between consecutive events for the same visitor is **more than 30 minutes**.
- Bot events are retained in the cleaned event file but excluded from human-behaviour KPIs.
- Bounce is defined for this project as a session containing exactly one event, and that event is `page_view`. The denominator includes sessions with at least one `page_view`.
- Conversion means a session contains at least one `purchase` event.
- Funnel figures count sessions containing each event type. They do not necessarily prove ordered progression.
- The dataset has no country, city or region field; traffic-source analysis is used instead.
- Engagement-time data is unavailable.
- Twenty missing visitor IDs were replaced with `UNKNOWN_<event_id>` placeholders. These are not genuine visitor identities.
- Ten invalid timestamps are retained in event totals but cannot be reliably assigned to time-based sessions.

## 8. Current reference results

These values are recorded in the supplied `reports/kpis.json` and should be revalidated after any data or logic changes.

| KPI | Reference result |
|---|---:|
| Cleaned event rows | 4,604 |
| Human events | 4,227 |
| Bot events | 377 |
| Unique human visitors with valid session timestamps | 592 |
| Human sessions in supplied session summary | 1,857 |
| Eligible sessions with page views | 1,831 |
| Bounced sessions | 685 |
| Bounce rate | 37.41% |
| Converted sessions | 149 |
| Conversion rate | 8.02% |
| Average events per human session | 2.27 |
| Invalid timestamp events | 10 |

The cleaning log records 20 missing visitor IDs replaced by synthetic placeholders. The supplied KPI JSON reports zero missing visitor IDs in the cleaned file because those values have already been replaced. Do not describe those 20 records as genuine visitor IDs.

## 9. Reports and deliverables

- `reports/kpis.json`: KPI outputs and project assumptions.
- `reports/charts/`: monthly trend, traffic-source, page-category and bounce-rate charts.
- `reports/sql_results/`: exported SQLite query results.
- `powerbi/hcl.pbix`: Power BI report file.
- `notebooks/website_traffic_analysis_P10.ipynb`: Python analysis notebook.
- `sql/`: SQL schema and query files. Oracle SQL execution and validation remain the final planned technical phase.

## 10. Data limitations

- Synthetic academic dataset; not real website analytics.
- No geographic attributes.
- No engagement-time field.
- Synthetic placeholder visitor IDs for 20 records.
- Ten invalid timestamps excluded from session-based time calculations.
- Funnel counts are session event-presence counts, not verified ordered paths.

## 11. Reproducibility and submission notes

1. Keep raw source files unchanged.
2. Run scripts from the project root.
3. Use the same cleaned CSV version across Python, Streamlit, Power BI and SQL.
4. Recheck KPI consistency after regenerating or modifying data.
5. Include screenshots or exported evidence of dashboard and query execution in the final submission.
6. Oracle SQL execution evidence should be added after the Oracle phase is completed.
