# Project Overview

**Power E-commerce Analytics — NorthPeak Commerce**
Engagement type: end-to-end analytics build · Duration: 12 weeks · Role: Data / BI Analyst (embedded with the commercial team)

---

## 1. Client context

NorthPeak Commerce is a multinational e-commerce retailer operating in 15 countries across five regions
(North America, Europe, APAC, LATAM, MEA). It sells 405 SKUs in six categories through three channels:
its own website, its mobile app, and third-party marketplaces.

| Dimension | Scale |
|---|---|
| Net revenue, FY2023–FY2025 | $23.69M |
| FY2025 net revenue | $9.57M (+18.3% YoY) |
| Orders (three years) | 87,107 |
| Order lines | 137,240 |
| Buying customers | 38,798 |
| SKUs | 405 in 6 categories, 24 sub-categories |
| Countries / regions | 15 / 5 |
| Channels | Website, Mobile App, Marketplace |

The business had grown quickly on paid acquisition and marketplace distribution. Growth was slowing, and
the leadership team could not explain why: revenue reporting existed, but there was no agreed definition
of margin, no view of customer quality, and no way to attribute profit to a category, channel or region.

---

## 2. Engagement objective

Replace a monthly spreadsheet pack with **one governed analytics product** that answers six executive
questions and quantifies the commercial value of acting on the answers:

1. Is revenue growth real, and is it accelerating or decaying?
2. Which products and categories create profit rather than just revenue?
3. How much growth comes from new customers versus the existing base?
4. Where does margin leak between gross sales and gross profit?
5. Who are the valuable customers, and which are about to be lost?
6. Which regions deserve investment, and which need a cost review?

---

## 3. Stakeholders and what they needed

| Stakeholder | Decision they own | What the solution had to give them |
|---|---|---|
| Chief Financial Officer | FY2026 plan, margin targets | One revenue and margin definition, reconciled to the ledger |
| Chief Marketing Officer | Media budget allocation | ROAS by channel, CAC by region, acquisition-channel quality |
| Head of E-commerce | Category and pricing strategy | Category margin, discount elasticity, SKU profitability |
| Head of Retention / CRM | Lifecycle campaigns | RFM segments, cohort decay, at-risk value |
| Regional General Managers (x5) | Local pricing and fulfilment | Regional margin, AOV, shipping cost, growth |
| Finance Business Partner | Monthly close commentary | Variance explanation with drill-through to order lines |

---

## 4. Scope

### In scope

- Data-quality assessment and remediation of four source extracts
- Dimensional model (star schema) at order-line grain
- 7 analytical SQL scripts covering sales, customers, RFM, profit, retention and executive KPIs
- Power BI semantic model with 40+ DAX measures and a 5-page executive dashboard
- Insight report, executive summary, KPI glossary and a quantified recommendation pack

### Out of scope (and why)

| Excluded | Reason |
|---|---|
| Live ERP / Shopify connectors | Source access was a static extract for the engagement |
| Inventory and stock-cover analysis | No inventory feed available; ABC analysis uses revenue instead |
| Attribution modelling (multi-touch) | Requires clickstream data not present in the extracts |
| Predictive churn model | Deferred to phase 2; the RFM and cohort layer provides the training features |

---

## 5. Approach

```mermaid
flowchart LR
    A["Week 1-2<br/>Discovery<br/>6 questions, KPI definitions"] --> B["Week 3-4<br/>Data audit<br/>140,334 raw lines profiled"]
    B --> C["Week 5-6<br/>Cleaning + model<br/>137,240 clean lines, star schema"]
    C --> D["Week 7-9<br/>Analysis<br/>7 SQL scripts, 60+ result sets"]
    D --> E["Week 10-11<br/>Dashboard<br/>5 pages, 40+ DAX measures"]
    E --> F["Week 12<br/>Insight + recommendations<br/>finance sign-off"]
```

### Phase 1 — Discovery (weeks 1–2)

Fourteen stakeholder interviews produced 31 candidate questions, consolidated into the six executive
questions and 22 KPIs. Every KPI was given a written definition, a formula, an owner and a target
audience before any data was touched. This step prevented the most common failure mode of BI projects:
building a fast dashboard that answers the wrong question.

### Phase 2 — Data audit (weeks 3–4)

The raw order extract contained 140,334 lines. Profiling found duplicate exports, currency-formatted
prices, blank dates, missing quantities, inconsistent status and region spellings, and 40 lines attached
to customers that did not exist in the CRM. The audit produced a defect register that became section 6 of
[`Data Dictionary.md`](Data%20Dictionary.md) and the acceptance tests in `01_data_cleaning.sql`.

### Phase 3 — Model and cleaning (weeks 5–6)

Four raw files became a star schema: `FactSales` at order-line grain, four conformed dimensions
(`DimCustomer`, `DimProduct`, `DimDate`, `DimRegion`) and a supporting `FactMarketingSpend`. Orphan
customers were routed to an unknown member rather than deleted, so revenue is never silently lost.
Row counts, grain, foreign keys and margin ranges were asserted after load.

### Phase 4 — Analysis (weeks 7–9)

Seven SQL scripts, each with a business objective and a documented output. The analysis deliberately goes
beyond descriptive reporting: RFM with year-over-year segment migration, cohort retention matrices, ABC
classification, a profit bridge, market-basket lift and ROAS/CAC decay.

### Phase 5 — Delivery (weeks 10–12)

A 5-page dashboard built on the same definitions, followed by an insight review with finance where every
headline number was traced back to an order-line query. The engagement closed with the recommendation
pack in [`Business Recommendations.md`](../reports/Business%20Recommendations.md).

---

## 6. Deliverables

| # | Deliverable | Location |
|---|---|---|
| 1 | Business requirements and 22 KPI definitions | [`docs/Business Requirements.md`](Business%20Requirements.md) |
| 2 | Data dictionary and quality rules | [`docs/Data Dictionary.md`](Data%20Dictionary.md) |
| 3 | Cleaning + star schema SQL | [`sql/01_data_cleaning.sql`](../sql/01_data_cleaning.sql) |
| 4 | Six analytical SQL scripts | [`sql/`](../sql) |
| 5 | Data model diagram | [`powerbi/data_model.png`](../powerbi/data_model.png) |
| 6 | DAX measure library | [`powerbi/dax_measures.md`](../powerbi/dax_measures.md) |
| 7 | Dashboard design specification | [`powerbi/visualization_plan.md`](../powerbi/visualization_plan.md) |
| 8 | Five dashboard pages | [`assets/dashboard_screenshots/`](../assets/dashboard_screenshots) |
| 9 | Insight report | [`docs/Insights Report.md`](Insights%20Report.md) |
| 10 | Executive summary | [`docs/Executive Summary.md`](Executive%20Summary.md) |
| 11 | Five quantified recommendations | [`reports/Business Recommendations.md`](../reports/Business%20Recommendations.md) |
| 12 | KPI glossary | [`reports/KPI Glossary.md`](../reports/KPI%20Glossary.md) |

---

## 7. Success criteria

| Criterion | Measure | Outcome |
|---|---|---|
| Single source of truth | One revenue definition used by finance and BI | **Achieved** — $9,573,165 in both SQL and DAX |
| Data quality | Duplicate and orphan lines eliminated | **Achieved** — 0 duplicates, 0 unresolved keys |
| Transparency | Every dashboard number traceable to SQL | **Achieved** — 7 scripts, all executable |
| Decision support | Recommendations quantified in money | **Achieved** — 5 initiatives, each sized |
| Usability | Executive can answer the six questions on one screen | **Achieved** — page 1 of the dashboard |
| Adoption | Replaces the monthly spreadsheet pack | Target: FY2026 Q1 |

---

## 8. Constraints and assumptions

**Constraints**

- Static extracts, no live database connection — the pipeline is reproducible rather than scheduled.
- No clickstream or CRM campaign data, so acquisition-channel *cost* is only available at region level.
- Three years of history, which limits seasonality analysis to three observations per calendar month.

**Assumptions (documented, not hidden)**

| Assumption | Impact if wrong |
|---|---|
| A sale is a delivered or shipped line | Revenue would rise if pending orders were included (~0.2% of lines) |
| Missing shipping cost = 0 | Margin overstated on 421 lines (0.3% of lines) |
| Returns excluded from revenue, analysed separately | Revenue is conservative versus a gross-shipment view |
| Marketing spend is fully attributable to the month it is booked | ROAS is a monthly approximation, not a cohort payback |
| Customer geography follows the CRM country, not the order header | Regional splits would shift for multi-country customers |

---

## 9. Risks and mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| Stakeholders disagree on the revenue definition | High | KPI glossary signed off before build; finance reconciliation in week 12 |
| Hidden data-quality defects resurface | Medium | Assertion pack re-runs on every load; reconciliation table published |
| Dashboard becomes a reporting dump | Medium | Page-level objective and "question answered" documented per page |
| Recommendations seen as academic | Medium | Every initiative sized in dollars with stated assumptions |
| Model does not scale to daily refresh | Low | Star schema and set-based SQL; incremental loading is on the roadmap |

---

## 10. What "good" looked like at the end

- The CFO could open one page and explain why growth slowed.
- The CMO could see that reallocating media was worth more than increasing it.
- The Head of Retention had a named list of 2,988 high-value customers who had gone quiet.
- Finance stopped maintaining a parallel spreadsheet.
