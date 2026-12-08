# Final Insights Summary
## Website Traffic and User Behaviour Analysis

### 1. Executive summary
This project analyses a synthetic website event dataset containing 4,604 cleaned event rows. After bot filtering, 4,227 human events remain. The supplied Python session summary contains 1,857 human sessions. The project examines traffic volume, page interest, traffic-source performance, conversion behaviour and the operationally defined bounce rate.

### 2. Key performance indicators

| KPI | Result |
|---|---:|
| Total cleaned event rows | 4,604 |
| Human events | 4,227 |
| Bot events | 377 (8.19%) |
| Unique human visitors with valid session timestamps | 592 |
| Human sessions in supplied session summary | 1,857 |
| Sessions with at least one page view | 1,831 |
| Bounced sessions | 685 |
| Bounce rate | 37.41% |
| Converted sessions | 149 |
| Conversion rate | 8.02% |
| Average events per human session | 2.27 |
| Invalid timestamp events | 10 |

**Definitions:** Bounce means exactly one `page_view` event in a session. Conversion means a session contains at least one `purchase` event. The bounce-rate denominator includes sessions with at least one page view.

### 3. Traffic-source performance

| Traffic source | Sessions | Converted sessions | Conversion rate |
|---|---:|---:|---:|
| Organic Search | 390 | 39 | 10.00% |
| Paid Search | 382 | 38 | 9.95% |
| Direct | 371 | 24 | 6.47% |
| Referral | 355 | 23 | 6.48% |
| Social | 351 | 25 | 7.12% |
| Other | 8 | 0 | 0.00% |

Organic Search has the highest session count and the highest conversion rate in the supplied results. Paid Search is close behind in both volume and conversion rate. Direct and Referral have lower conversion rates than Search sources. The `Other` category has only eight sessions, so its 0% observed conversion rate should not be treated as a stable performance estimate.

### 4. Most-viewed pages

| Page | Page type | Page views |
|---|---|---:|
| `/products` | category | 485 |
| `/search` | search | 470 |
| `/` | home | 463 |
| `/blog` | content | 409 |
| `/unknown` | unknown | 6 |

The products/category page receives the most page views, followed by search and the home page. These counts describe page-view volume; they do not independently establish user satisfaction or page effectiveness.

### 5. Conversion funnel

| Event stage | Sessions containing event | From previous stage |
|---|---:|---:|
| page_view | 1,831 | — |
| product_view | 1,156 | 63.13% |
| add_to_cart | 690 | 59.69% |
| begin_checkout | 382 | 55.36% |
| purchase | 149 | 39.01% |

The largest proportional decline between adjacent reported stages is from `begin_checkout` to `purchase` (39.01% carry-through). This is a useful point for further investigation. These figures count sessions containing each event type; they are not proof that each individual session followed the stages in strict chronological order.

### 6. Bounce rate by landing-page type

| Landing page type | Eligible sessions | Bounced sessions | Bounce rate |
|---|---:|---:|---:|
| home | 462 | 189 | 40.91% |
| content | 408 | 162 | 39.71% |
| category | 485 | 171 | 35.26% |
| search | 470 | 161 | 34.26% |
| unknown | 6 | 2 | 33.33% |

Home and content landing pages have the highest bounce rates among the listed categories. These areas are reasonable candidates for reviewing content relevance, navigation clarity and calls to action. The `unknown` category has a very small denominator and should not be compared strongly with the larger categories.

### 7. Recommendations

1. Review the home and content landing pages to understand why their bounce rates are higher.
2. Examine the checkout experience because the reported funnel has its lowest adjacent-stage carry-through at the purchase stage.
3. Preserve and monitor Organic Search and Paid Search, which show the strongest conversion rates among the larger traffic sources.
4. Investigate the small `Other` source category only after more data is available.
5. Keep bot filtering, UTC normalisation and the 30-minute session rule consistent across Python, Power BI, Streamlit and Oracle SQL.
6. Retain explicit handling for the 20 synthetic `UNKNOWN_` visitor IDs and 10 invalid timestamps when comparing session counts across tools.

### 8. Limitations
- The dataset is synthetic and should not be presented as real business traffic.
- There are no geographic fields, so regional performance cannot be measured.
- Engagement-time data is unavailable.
- Funnel counts are event-presence counts rather than verified ordered journeys.
- Twenty missing visitor IDs were replaced by synthetic `UNKNOWN_<event_id>` values. They are placeholders, not real visitors.
- Ten timestamps are invalid and are excluded from time-based sessionisation.

### 9. Conclusion
The analysis indicates that Search traffic is the strongest source by conversion rate, the `/products` page leads page-view volume, and home/content landing pages have the highest reported bounce rates. The checkout-to-purchase transition is the main funnel area to investigate. These findings should be interpreted within the stated definitions and synthetic-data limitations.
