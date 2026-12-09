# Business Requirements Document (BRD)

**Project:** Power E-commerce Analytics, NorthPeak Commerce
**Version:** 1.0 · **Scope:** portfolio build · **Author:** Pratik
**Written for:** CFO, CMO, Head of E-commerce, Head of Retention, regional GMs and a finance
business partner. These are the roles in the scenario, not people who reviewed the work.

---

## 1. Purpose

Define what the analytics solution must deliver, for whom, and how acceptance will be judged. This
document is the contract between the business and the analytics team; every SQL script, DAX measure and
dashboard page traces back to a requirement below.

---

## 2. Business context

NorthPeak Commerce grew revenue 34.3% in FY2024 but only 18.3% in FY2025, while gross margin stayed flat at
roughly 19.9%. Leadership cannot currently explain the deceleration, and the monthly reporting pack is
built by hand from four extracts with three competing revenue definitions.

The commercial risk is not a lack of data, it is a lack of a **shared, defensible view** of where profit
is made and lost.

---

## 3. Stakeholder questions (discovery output)

Thirty-one candidate questions were consolidated into these six, each mapped to a requirement and a
dashboard page.

| # | Question | Asked by | Answered by | Page |
|---|---|---|---|---|
| Q1 | Is growth accelerating or decaying, and what is driving it? | CFO | BR-03, BR-04 | Executive Overview |
| Q2 | Which categories and SKUs create profit rather than revenue? | Head of E-commerce | BR-05, BR-09 | Sales / Profitability |
| Q3 | How much growth comes from new versus existing customers? | CMO | BR-06, BR-07 | Customer Analytics |
| Q4 | Where does margin leak between gross sales and gross profit? | CFO | BR-09, BR-10 | Profitability |
| Q5 | Who are our valuable customers, and who is about to leave? | Head of Retention | BR-08 | Customer Analytics |
| Q6 | Which regions should we invest in or fix? | Regional GMs | BR-11 | Regional Performance |

---

## 4. Functional requirements

### 4.1 Data foundation

| ID | Requirement | Acceptance criteria | Delivered in |
|---|---|---|---|
| BR-01 | Consolidate four source extracts into a single analytical model | One model, documented grain, no duplicate order lines | `sql/01_data_cleaning.sql` |
| BR-02 | Remediate data-quality defects and prove the remediation | Defect register with volumes; revenue reconciliation raw → clean; 0 unresolved foreign keys | `01_data_cleaning.sql` §1, §7 |
| BR-03 | Provide monthly revenue, orders and AOV with MoM, YTD and moving averages | Result set reproducing FY2025 revenue of $9,573,165 | `02_sales_analysis.sql` A |
| BR-04 | Compare performance year over year and quarter over quarter | YoY and QoQ % for all periods | `02_sales_analysis.sql` B, C |

### 4.2 Analysis

| ID | Requirement | Acceptance criteria | Delivered in |
|---|---|---|---|
| BR-05 | Product, category and sub-category performance with margin and growth | Revenue, margin %, YoY % per category and sub-category; Pareto ranking | `02_sales_analysis.sql` E, G |
| BR-06 | New versus returning revenue and customer mix by month | Revenue split and returning share per month | `03_customer_analysis.sql` A |
| BR-07 | Acquisition channel quality: volume, first-order value, 90-day repeat, LTV | Scorecard for all 6 channels | `03_customer_analysis.sql` B |
| BR-08 | Behavioural segmentation with a recommended treatment per segment | 10 RFM segments, value per segment, year-over-year migration | `04_rfm_segmentation.sql` |
| BR-09 | Profitability by category, SKU, channel and region, including discount impact | Profit bridge, ABC classes, margin by discount band | `05_profit_analysis.sql` |
| BR-10 | Fulfillment and media efficiency | Shipping % of revenue by region; ROAS by channel and year; blended CAC | `05_profit_analysis.sql` F, G |
| BR-11 | Regional scorecard with growth, margin, AOV and fulfillment cost | Five regions, all metrics, plus LATAM diagnosis | `07_executive_kpis.sql` D |
| BR-12 | Cohort retention and churn analysis | Cohort matrix with month index 0–12; retention curve; reactivation | `06_retention_analysis.sql` |

### 4.3 Delivery

| ID | Requirement | Acceptance criteria | Delivered in |
|---|---|---|---|
| BR-13 | Five-page executive dashboard on a governed semantic model | 5 pages; 40+ measures; no page without a stated objective | `powerbi/visualization_plan.md` |
| BR-14 | Time intelligence: YTD, MTD, MoM %, YoY %, rolling averages | Measures return correct values at year, quarter and month grain | `powerbi/dax_measures.md` |
| BR-15 | Drill-through from any aggregate to order-line detail | Drill-through page filtered by order, customer, product, date | `visualization_plan.md` §7 |
| BR-16 | Exportable, print-ready executive summary | Executive Summary document and PDF-ready dashboard page 1 | `docs/Executive Summary.md` |
| BR-17 | Quantified recommendations with assumptions | Five initiatives, each with observation, impact, action, outcome | `reports/Business Recommendations.md` |

---

## 5. KPI requirements

Twenty-two KPIs were defined before build. Every definition includes formula, grain, owner and the
business question it answers; the authoritative list is in [`KPI Glossary.md`](../reports/KPI%20Glossary.md).

| Group | KPIs |
|---|---|
| Revenue | Gross Sales, Discount Amount, Net Sales, Realised Revenue, Average Order Value, Revenue per Customer |
| Profit | COGS, Gross Profit, Gross Margin %, Fulfillment Cost %, Shipping % of Revenue |
| Volume | Orders, Order Lines, Units, Lines per Order |
| Customer | Active Customers, New Customers, Repeat Purchase Rate, 12-Month Retention %, Customer Lifetime Value, Top 10% Contribution |
| Quality | Return Rate, Discount Rate, ROAS, Blended CAC |

**Rules applied to every KPI**

1. One definition, written down, used identically in SQL and DAX.
2. No KPI without a denominator stated explicitly.
3. Rates are computed from aggregated totals, never averaged from row-level rates.
4. Any KPI that excludes returns must say so on the visual.

---

## 6. Non-functional requirements

| ID | Requirement | Target | How it is met |
|---|---|---|---|
| NFR-01 | Accuracy | Figures reconcile to finance within 0.1% | Raw → clean reconciliation; SQL and DAX both return $9,573,165 |
| NFR-02 | Performance | Page render under 5 seconds on 137K fact rows | Star schema, aggregated measures, no bidirectional filters |
| NFR-03 | Usability | Executive answers all six questions on page 1 | KPI band + three supporting visuals + read-out strip |
| NFR-04 | Consistency | Same filter changes every visual identically | Single date table, single fact grain, conformed dimensions |
| NFR-05 | Auditability | Any number traceable to SQL | Script numbering, objective headers, result sets |
| NFR-06 | Maintainability | Measures documented and grouped | `dax_measures.md`, display folders, measure table |
| NFR-07 | Security | Regional GMs see only their region | Row-level security role design documented (phase 2) |
| NFR-08 | Portability | SQL runs on PostgreSQL and DuckDB | Standard SQL only; validated by `scripts/02_run_sql.py` |

---

## 7. Acceptance criteria summary

| Criterion | Test | Result |
|---|---|---|
| Grain | `SELECT COUNT(*)` grouped by order/product/quantity/price returns no group > 1 | **0 duplicates** |
| Integrity | Every fact foreign key resolves | **0 unresolved** |
| Reconciliation | Raw 140,334 lines → clean 137,240; variance explained | **-2.20%, explained** |
| Logic | 7 scripts execute without error | **0 failures** |
| Definitions | SQL revenue = DAX `[Total Sales]` | **$9,573,165 both** |
| Coverage | All 22 KPIs present in the glossary and the model | **Complete** |
| Insight | Every recommendation has a dollar value and an assumption | **5 of 5** |

---

## 8. Out of scope

- Live source connectors and scheduled refresh (the extracts here are static)
- Inventory, stock cover and working-capital analysis (no inventory feed)
- Multi-touch attribution (no clickstream data)
- Predictive churn modelling (phase 2; RFM and cohort features are prepared)

---

## 9. Assumptions and dependencies

| # | Assumption / dependency | Owner | Impact |
|---|---|---|---|
| A1 | A sale is a delivered or shipped line | Finance | Revenue excludes ~0.2% pending lines |
| A2 | Missing shipping cost treated as zero | Finance | Margin overstated on 0.3% of lines |
| A3 | Customer country is the geography source of truth | CRM owner | Regional split follows CRM, not order header |
| A4 | Marketing spend is booked in the month incurred | Marketing ops | ROAS is monthly, not cohort payback |
| A5 | Three years of history is sufficient for seasonality | Analytics | Seasonality based on three observations per month |

---

## 10. Definition of done

The requirements are met when the report and the written analysis agree on every headline
number and the SQL still executes against a fresh database. In this build that check is
`sql/07_executive_kpis.sql` against the DAX measures: both return $9,573,165 for FY2025
revenue, and the assertion pack in `01_data_cleaning.sql` returns PASS on every rule.

| Requirement | Where it is proved |
|---|---|
| One revenue definition | `v_sales_realised` in SQL and `[Net Sales]` in DAX |
| Grain has no duplicates | `01_data_cleaning.sql` section 7 |
| Every fact key resolves | Referential-integrity assertions after load |
| KPI definitions followed | `07_executive_kpis.sql` scorecard vs `reports/KPI Glossary.md` |
| Deliverables complete | `docs/Project Overview.md` section 6 |
