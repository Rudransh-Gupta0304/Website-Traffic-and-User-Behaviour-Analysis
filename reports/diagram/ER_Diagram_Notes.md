# ER Diagram – Website Traffic & User Behaviour Analysis

## Database design
The SQLite database uses a **star schema**. `FACT_WEB_EVENT` is the central fact table and connects to six dimension tables:

- `DIM_VISITOR` – visitor identifier details
- `DIM_PAGE` – page URL and page category
- `DIM_TRAFFIC_SOURCE` – source name and source grouping
- `DIM_DEVICE` – device category
- `DIM_EVENT_TYPE` – type of website event
- `DIM_DATE` – calendar date attributes

## Relationships
Each dimension table has a one-to-many relationship with `FACT_WEB_EVENT` through its primary key and the corresponding foreign key in the fact table. One dimension record can be referenced by many event records.

| Dimension | Primary key | Foreign key in fact table |
|---|---|---|
| DIM_VISITOR | visitor_key | visitor_key |
| DIM_PAGE | page_key | page_key |
| DIM_TRAFFIC_SOURCE | source_key | source_key |
| DIM_DEVICE | device_key | device_key |
| DIM_EVENT_TYPE | event_type_key | event_type_key |
| DIM_DATE | date_key | date_key (nullable) |

## Fact table
`FACT_WEB_EVENT` stores event-level records, including event identifier, dimension keys, UTC timestamp, session identifier, user agent, and bot flag.

## Important implementation notes
- `date_key` is nullable because events with invalid timestamps are retained without a matching date dimension key.
- `session_id` is stored as an attribute in `FACT_WEB_EVENT`; the current SQLite schema does not contain a separate session table.
- The diagram reflects the actual tables and foreign-key constraints found in `data/website_traffic.db`.

## Files
- `Website_Traffic_ER_Diagram.png` – image for reports and presentations
- `Website_Traffic_ER_Diagram.pdf` – printable diagram
- `Website_Traffic_ER_Diagram.svg` – scalable vector image
- `website_traffic_erd.dot` – editable Graphviz source
