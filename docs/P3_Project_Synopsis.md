# P3 – Project Synopsis
## Website Traffic and User Behaviour Analysis

### 1. Introduction
Websites generate event records when visitors view pages, explore products, add items to carts, begin checkout and complete purchases. Analysing these records can help explain how traffic reaches a website, how visitors interact with its pages and where users may leave before completing a purchase.

This project, **Website Traffic and User Behaviour Analysis**, uses a supplied website-event dataset to demonstrate a complete analytics workflow: data preparation, session-based analysis, database querying, KPI calculation and dashboard reporting.

### 2. Problem statement
Raw website event data may contain duplicate records, missing values, inconsistent labels, invalid timestamps and automated bot activity. Without cleaning and a consistent method for defining sessions and metrics, the resulting analysis may be misleading. The project addresses this by preparing the supplied data, applying documented analytical rules and presenting the resulting website performance measures in accessible reports and dashboards.

### 3. Aim
To transform supplied website event data into reliable analytical outputs that describe traffic patterns, visitor sessions, page performance, bounce behaviour and purchase conversions.

### 4. Methodology
1. **Dataset inspection:** review event, page and traffic-source files and their fields.
2. **Data cleaning:** identify duplicate rows, handle missing or inconsistent values, standardise categories and flag bot records.
3. **Sessionisation:** parse valid timestamps as UTC and create visitor sessions using a 30-minute inactivity rule.
4. **Database preparation:** load the cleaned data into SQLite and organise analytical data using a star-schema design.
5. **SQL analysis:** execute queries for event, session, bounce, conversion and related metrics; export query results.
6. **Python analysis:** calculate KPIs, examine traffic-source and page-category performance, and generate charts.
7. **Dashboard development:** present interactive views in Streamlit and Power BI.
8. **Documentation:** prepare the ER diagram, data-quality report, final insights summary and README.

### 5. Tools and technologies
- **Python:** data cleaning, sessionisation, analysis and visualisation.
- **Pandas / NumPy:** data manipulation and numerical operations.
- **SQLite:** relational storage and SQL querying.
- **Jupyter Notebook:** documented analytical workflow.
- **Streamlit:** interactive web dashboard.
- **Power BI:** data modelling and business intelligence reporting.
- **Excel / CSV:** data inspection and exchange.

### 6. Scope
The analysis covers event totals, human and bot records, visitors, sessions, page views, traffic sources, page categories, bounce behaviour and purchase conversions. It uses the supplied dataset and does not represent live website tracking. Geographic analysis is outside the available data scope because no region, country or city field is supplied. Engagement time is also outside scope because no engagement-duration field is available.

### 7. Expected deliverables
- Raw and cleaned dataset files.
- Data-cleaning and analysis scripts.
- SQLite database and SQL query outputs.
- Jupyter Notebook with analysis.
- Streamlit dashboard.
- Power BI report.
- ER diagram and supporting database notes.
- Data Quality Report, Final Insights Summary and README.

### 8. Conclusion
The project demonstrates how a structured analytics pipeline can convert raw website event records into interpretable performance measures. By combining Python, SQLite, Streamlit and Power BI, it provides a reproducible academic example of website traffic and user-behaviour analysis. Findings must be interpreted within the dataset's limitations and the definitions documented in the project.
