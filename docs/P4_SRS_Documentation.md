# P4 – Software Requirements Specification (SRS)
## Website Traffic and User Behaviour Analysis

### 1. Introduction

#### 1.1 Purpose
This SRS describes the functional scope, users, inputs, processing rules, outputs and quality requirements for the Website Traffic and User Behaviour Analysis project. It is written for the implemented academic analytics solution.

#### 1.2 Scope
The system processes supplied website event, page and traffic-source data. It cleans and structures the records, creates session-based measures, stores analytical data in SQLite, calculates KPIs and exposes results through Streamlit and Power BI reports.

The system is an offline/batch analytics project. It does not collect live website events, authenticate website visitors, or provide real-time tracking.

#### 1.3 Intended users
- **Project analyst/student:** runs the scripts, reviews data quality and interprets results.
- **Dashboard user/evaluator:** explores the prepared metrics and reports.
- **Project maintainer:** updates datasets, scripts, database and documentation.

### 2. Overall description

#### 2.1 Product perspective
The solution is a set of connected project components:
- CSV datasets as source inputs.
- Python scripts for cleaning, analysis and database loading.
- SQLite as the relational database.
- Jupyter Notebook for reproducible analysis.
- Streamlit for interactive dashboard presentation.
- Power BI for data modelling and report presentation.

#### 2.2 Operating environment
- Desktop operating system capable of running Python and SQLite.
- Python environment with the project's required packages.
- Jupyter Notebook environment.
- Web browser for the Streamlit dashboard.
- Power BI Desktop for opening and reviewing the `.pbix` report.

#### 2.3 Constraints
- Analysis is limited to fields available in the supplied dataset.
- No geographic fields are available; regional comparisons cannot be calculated.
- No engagement-duration field is available; engagement time cannot be calculated.
- Invalid timestamps cannot be used for time-based session metrics.
- Results depend on the documented bot-detection and sessionisation rules.

### 3. Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | The system shall read the supplied event, page and traffic-source datasets from the project data folders. |
| FR-02 | The system shall identify and handle duplicate event records during data cleaning. |
| FR-03 | The system shall standardise missing or inconsistent page, event, source and device values according to the cleaning process. |
| FR-04 | The system shall flag bot records and exclude bot traffic from human-behaviour KPIs. |
| FR-05 | The system shall parse valid event timestamps and convert them to UTC for analysis. |
| FR-06 | The system shall group eligible visitor events into sessions using a new-session threshold of more than 30 minutes of inactivity. |
| FR-07 | The system shall load prepared analytical data into the SQLite database. |
| FR-08 | The system shall support SQL queries for event, session, bounce and conversion analysis and export query results. |
| FR-09 | The system shall calculate website KPIs, including event totals, sessions, bounce rate and conversion rate. |
| FR-10 | The system shall generate analytical charts for monthly trends, traffic-source performance, page-category performance and bounce rate by landing-page type. |
| FR-11 | The Streamlit dashboard shall display the prepared website traffic and behaviour analysis. |
| FR-12 | The Power BI report shall present the project's analytical model and report visuals. |
| FR-13 | The project shall provide documentation for data quality, findings, database relationships and project setup. |

### 4. Data requirements

#### 4.1 Input data
The project uses the following source datasets:
- `raw_events.csv` – event-level records, including event identifier, visitor identifier, timestamp, page URL, event type, traffic source, device type and user-agent information.
- `pages.csv` – page lookup information used to classify page URLs.
- `traffic_sources.csv` – traffic-source lookup information used to standardise and group sources.

#### 4.2 Prepared data
Cleaned files are stored under `data/clean/`, including event, page and traffic-source data, session-level data, duplicate records and a data-quality log.

#### 4.3 Database
The project stores analytical data in `data/website_traffic.db`. Its documented design uses a central event fact table and dimensions for visitor, page, traffic source, device, event type and date. The ER diagram and SQLite schema are the authoritative references for actual table and key details.

### 5. Business rules and metric definitions

1. **Session timeout:** a new session begins when consecutive events for a visitor are separated by more than 30 minutes.
2. **Timezone:** valid timestamps are converted to UTC before sessionisation.
3. **Bot exclusion:** bot-flagged records are excluded from human visitor, session, bounce, conversion, funnel, page, source and device performance measures.
4. **Bounce:** a bounced session contains exactly one `page_view` event. Only sessions with at least one `page_view` event are included in the bounce-rate denominator.
5. **Conversion:** a session is converted if it contains at least one `purchase` event.
6. **Funnel:** stage totals count sessions containing each event type; the stage counts are not proof of sequential progression by every session.
7. **Missing/invalid data:** invalid timestamps are retained in event totals but cannot be assigned to timestamp-based sessions. Missing visitor identifiers are handled according to the cleaning script and must not be interpreted as verified visitor identities when replaced by synthetic placeholders.
8. **Geography:** no regional KPI is produced because geographic attributes are absent from the supplied data.

### 6. External interface requirements

#### 6.1 User interface
- Streamlit shall provide a browser-based dashboard for exploring prepared metrics.
- Power BI shall provide a report file that can be opened in Power BI Desktop.
- Dashboard/report labels should identify the metrics and dimensions being displayed.

#### 6.2 Software interfaces
- Python scripts read and write CSV files and interact with SQLite.
- SQL scripts define/query the relational database.
- The Jupyter Notebook documents and runs analysis steps.
- Streamlit reads prepared project data for dashboard presentation.
- Power BI consumes the prepared model/data for reporting.

### 7. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 – Reproducibility | Scripts and documented inputs should allow the analysis to be rerun from the project root. |
| NFR-02 – Data integrity | Database keys and relationships should be maintained according to the SQLite schema. |
| NFR-03 – Consistency | Metric definitions should be documented and applied consistently across analytical outputs. |
| NFR-04 – Usability | Dashboard and report visuals should use clear titles, labels and readable KPI values. |
| NFR-05 – Maintainability | Code, data, reports, SQL and documentation should remain organised in separate project folders. |
| NFR-06 – Traceability | Data-quality actions and analytical assumptions should be documented. |
| NFR-07 – Portability | The project should use relative project paths where practical and include setup instructions in the README. |

### 8. Assumptions and dependencies
- The supplied CSV files are the agreed input dataset for this project.
- Python and the required packages are installed in the execution environment.
- SQLite is available through Python's standard database support.
- Power BI Desktop is required to open and interact with the `.pbix` report.
- The quality and meaning of the outputs depend on the source data and documented definitions.

### 9. Acceptance criteria
The project is acceptable when:
- The cleaning workflow produces the documented cleaned files and data-quality log.
- Session and KPI calculations follow the stated business rules.
- The SQLite database can be opened and the project SQL queries can be executed.
- The analysis notebook runs against the prepared project data.
- The Streamlit dashboard loads the prepared data and displays its analysis.
- The Power BI report opens and displays the project report.
- The ER diagram, data-quality report, final insights summary and README are included.

### 10. Limitations
This project is an academic analysis of a supplied dataset, not a production web analytics platform. It does not include live event ingestion, user authentication, role-based access, real-time alerts, geographic analytics or engagement-time measurement. Oracle SQL execution is a separate pending implementation task and is not treated as a completed system dependency in this SRS.
