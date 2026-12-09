# Project Overview

**Power E-commerce Analytics (NorthPeak Commerce)**
Build type: self-directed portfolio project · Scope: data build, SQL analysis, semantic
model, five-page report, recommendations

---

## 1. The brief I wrote for myself

I wanted a project that covers the work a BI analyst actually gets handed: a business with
a reporting problem, source extracts nobody trusts, and an executive who wants one answer
to one question. So I invented a retailer with those problems and worked it as a brief.

NorthPeak Commerce sells 405 SKUs in six categories through its own website, a mobile app
and third-party marketplaces, in 14 countries across five regions. It grew on paid
acquisition and marketplace volume, and then growth halved. Revenue reporting exists.
Margin, customer quality and profit by category do not.

Everything in this repository, including the company, is synthetic. The SQL, the model and
the report are real; the business is a scenario.

| Dimension | Scale |
|---|---|
| Net revenue, FY2023-FY2025 | $23.69M |
| FY2025 net revenue | $9.57M (+18.3% YoY) |
| Orders (three years) | 87,107 |
| Order lines | 137,240 |
| Buying customers | 38,798 |
| SKUs | 405 in 6 categories, 24 sub-categories |
| Countries / regions | 15 / 5 |
| Channels | Website, Mobile App, Marketplace |

## 2. The six questions

The report is only allowed to answer these. Anything that did not serve one of them stayed
out of scope, which is how the pages ended up five rather than fifteen.

1. Is revenue growth real, and is it accelerating or decaying?
2. Which products and categories create profit, not just revenue?
3. How much growth comes from new customers versus the existing base?
4. Where does margin leak between gross sales and gross profit?
5. Who are the valuable customers, and which of them are about to be lost?
6. Which regions deserve investment, and which need a cost review?

## 3. Audiences the pages are written for

| Audience | Decision they own | What the report gives them |
|---|---|---|
| CFO | FY2026 plan and margin targets | One revenue and margin definition, reconciled across layers |
| CMO | Media budget allocation | ROAS by channel, CAC by region, acquisition-channel quality |
| Head of E-commerce | Category and pricing strategy | Category margin, discount depth by band, SKU profitability |
| Head of Retention / CRM | Lifecycle campaigns | RFM segments, cohort decay, at-risk revenue |
| Regional GMs | Local pricing and fulfillment | Regional margin, AOV, shipping cost as a share of revenue |

These are roles in the scenario, not people I interviewed. The questions behind them are
the ones I get asked at work, written down before I started building.

## 4. Scope

**In scope**

- Data-quality assessment and remediation of four source extracts
- Star schema at order-line grain
- Seven analytical SQL scripts covering sales, customers, RFM, profit, retention and
  executive KPIs
- Power BI semantic model with a documented measure library and a five-page report
- Insight report, executive summary, KPI glossary and a priced recommendation pack

**Out of scope, and why**

| Excluded | Reason |
|---|---|
| Live ERP or Shopify connectors | The scenario uses static extracts, so the pipeline is reproducible rather than scheduled |
| Inventory and stock-cover analysis | No inventory feed exists; the ABC analysis uses revenue instead |
| Multi-touch attribution | Needs clickstream data the extracts do not contain |
| Predictive churn | Phase two; the RFM and cohort layers are the features it would need |

## 5. How I built it, in order

```mermaid
flowchart LR
    A["1 · Definitions<br/>6 questions, 22 KPIs"] --> B["2 · Audit<br/>140,334 raw lines profiled"]
    B --> C["3 · Clean + model<br/>137,240 lines, star schema"]
    C --> D["4 · Analysis<br/>7 SQL scripts"]
    D --> E["5 · DAX + report<br/>5 pages"]
    E --> F["6 · Recommendations<br/>5 initiatives, priced"]
```

**1 · Definitions first.** Twenty-two KPIs written down with formula, grain and audience
before any query. This is the step that stopped the report from becoming a wall of charts
that answers the wrong question.

**2 · Audit before trust.** The raw order extract had 140,334 lines. Profiling found
duplicate exports, prices stored as text, blank dates, missing quantities, inconsistent
status and region spellings, and 40 orders attached to customers missing from the CRM. The
defect register became section 8 of the data dictionary and the acceptance tests in
`01_data_cleaning.sql`.

**3 · Clean and model.** Four raw files became a star schema: `FactSales` at order-line
grain, four conformed dimensions and a supporting marketing-spend fact. Orphan customers go
to an unknown member instead of being deleted, so revenue is never silently lost. Row
counts, grain, foreign keys and margin ranges are asserted after load.

**4 · Analyse in SQL.** Seven scripts, each with its business question at the top. The work
goes past descriptive reporting: RFM with year-over-year segment migration, cohort retention
matrices, ABC classification, a profit bridge, market-basket lift, ROAS and CAC decay.

**5 · Build the report on the same definitions.** Five pages, one date table,
single-direction relationships, every measure documented. The reconciliation test is that
`v_sales_realised` and `[Net Sales]` return the same number.

**6 · Price the findings.** Six recommendations, each with observation, impact, owner and
horizon. Not "reduce discounts" but "cap depth at 25%, worth about $102K of annual gross
profit, owned by pricing, live in 90 days".

## 6. Deliverables

| # | Deliverable | Location |
|---|---|---|
| 1 | Requirements and 22 KPI definitions | [`Business Requirements.md`](Business%20Requirements.md) |
| 2 | Data dictionary and quality rules | [`Data Dictionary.md`](Data%20Dictionary.md) |
| 3 | Cleaning and star-schema SQL | [`sql/01_data_cleaning.sql`](../sql/01_data_cleaning.sql) |
| 4 | Six analytical SQL scripts | [`sql/`](../sql) |
| 5 | Data model diagram | [`powerbi/data_model.png`](../powerbi/data_model.png) |
| 6 | DAX measure library | [`powerbi/dax_measures.md`](../powerbi/dax_measures.md) |
| 7 | Report page specification | [`powerbi/visualization_plan.md`](../powerbi/visualization_plan.md) |
| 8 | Five report pages | [`assets/dashboard_screenshots/`](../assets/dashboard_screenshots) |
| 9 | Insight report | [`Insights Report.md`](Insights%20Report.md) |
| 10 | Executive summary | [`Executive Summary.md`](Executive%20Summary.md) |
| 11 | Six priced recommendations | [`reports/Business Recommendations.md`](../reports/Business%20Recommendations.md) |
| 12 | KPI glossary | [`reports/KPI Glossary.md`](../reports/KPI%20Glossary.md) |

## 7. What done looked like

| Criterion | Measure | Outcome |
|---|---|---|
| One source of truth | One revenue definition used everywhere | Achieved: $9,573,165 in both SQL and DAX |
| Data quality | Duplicates and orphan keys eliminated | Achieved: 0 duplicates, 0 unresolved keys |
| Transparency | Every report number traceable to SQL | Achieved: 7 scripts, all executable |
| Decision support | Recommendations priced in money | Achieved: 5 initiatives, each sized |
| Usability | Six questions answerable from page 1 | Achieved, with drill-through for the rest |

## 8. Constraints and assumptions

**Constraints**

- Static extracts, no live connection, so the pipeline is reproducible rather than scheduled.
- No clickstream or CRM campaign data, so acquisition cost only exists at region level.
- Three years of history limits seasonality analysis to three observations per month.

**Assumptions, written down rather than buried**

| Assumption | What happens if it is wrong |
|---|---|
| A sale is a delivered or shipped line | Revenue rises if pending orders are included, about 0.2% of lines |
| Missing shipping cost treated as 0 | Margin overstated on 421 lines, 0.3% of the fact table |
| Returns excluded from revenue and analysed separately | Revenue is conservative against a gross-shipment view |
| Media spend attributed to the month it is booked | ROAS is a monthly approximation, not a cohort payback |
| Customer geography follows the CRM country | Regional splits shift for multi-country customers |

## 9. Risks I had to manage

| Risk | How I handled it |
|---|---|
| Two definitions of revenue creeping back in | KPI glossary is the only source, and the SQL and DAX figures are reconciled in `07_executive_kpis.sql` |
| Data-quality defects being invisible | Assertion pack runs on every load and fails loudly |
| Report turning into a reporting dump | Each page has one objective and a written question it settles |
| Recommendations reading as academic | Every initiative is priced, with its assumptions stated |
| Model not scaling to daily refresh | Star schema and set-based SQL; incremental loading is the next step, not a claim |
