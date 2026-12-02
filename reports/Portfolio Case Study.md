# Portfolio Case Study — Power E-commerce Analytics

**A twelve-week analytics engagement, start to finish, in one repository.**

---

## Situation

NorthPeak Commerce is a multinational e-commerce retailer: 405 SKUs, six categories, three channels,
15 countries, and roughly $9.6M of annual revenue. It had grown fast — 34% in FY2024 — and then growth
halved. Management had revenue reports, but three different definitions of revenue, no agreed margin
definition, and no way to attribute profit to a category, channel or region.

The monthly reporting pack was assembled by hand from four CSV extracts. Analysts spent the first week of
every month reconciling numbers instead of explaining them.

## Task

Build one governed analytics product that answers six executive questions — revenue trend, product
profitability, customer retention, margin leakage, customer segmentation, regional performance — and
quantify what acting on the answers is worth.

I owned the engagement end to end: requirements, data quality, modelling, SQL analysis, the Power BI
semantic model, the dashboard, and the recommendation pack.

## Action

**1 · Started with the decision, not the data.**
Fourteen stakeholder interviews produced 31 candidate questions, consolidated into six. Every KPI was
defined in writing — formula, grain, owner — before a single query was written. That document
(`docs/Business Requirements.md`) later settled a finance dispute about whether returns belong in revenue.

**2 · Audited the extracts before trusting them.**
140,334 raw order lines. The audit found 2,400 duplicate lines, 7,056 currency-formatted prices
(`$1,234.00` stored as text), 211 undated lines, 561 lines with no quantity, ~25,000 inconsistently cased
status values, ~14,000 free-text region spellings, and 40 orders belonging to customers that did not exist
in the CRM. Each defect was quantified and handled explicitly — orphan customers were routed to an
unknown member rather than dropped, because silently deleting revenue is how dashboards lose credibility.

**3 · Modelled at the right grain.**
One fact table at order-line grain, four conformed dimensions, one supporting marketing-spend fact. Line
grain means returns, shipping cost and margin are analysable without a second fact table, and order-level
metrics use `DISTINCTCOUNT(OrderID)`.

**4 · Analysed in SQL, not in the BI tool.**
Seven scripts with documented objectives and outputs: trend and seasonality with window functions; RFM
with `NTILE(5)` and year-over-year segment migration; cohort retention with month-index arithmetic;
ABC classification; a profit bridge; market-basket lift; and a governed KPI scorecard. They run on
PostgreSQL syntax and are executed end-to-end against DuckDB by a committed validation script — so the
repository proves the SQL works rather than claiming it does.

**5 · Built the dashboard on the same definitions.**
Five pages, 71 DAX measures, one date table, single-direction relationships. The SQL view `v_sales_realised`
and the DAX measure `[Total Sales]` return exactly the same number — that reconciliation is the whole point
of a semantic layer.

**6 · Turned findings into money.**
Six recommendations, each with observation, quantified impact, owner and horizon. Not "reduce discounts"
but "cap depth at 25%, worth ~$102K of annual gross profit, owned by Pricing, live in 90 days".

## Result

| Outcome | Evidence |
|---|---|
| One revenue definition, reconciled | $9,573,165 in both SQL and DAX |
| Data quality proven, not asserted | 140,334 → 137,240 lines, 0 duplicates, 0 orphan keys, variance explained |
| Growth explained | 34.3% → 18.3%, driven by customer count (+16.2%) not value (+1.9%) |
| Margin localised | 18.0% lost to discounts, 11.0% of net sales to returns, 17.6% of lines loss-making |
| Customers segmented | 10 RFM segments; $5.57M of revenue sitting in at-risk segments |
| Recommendations quantified | ~$393K annual gross profit across five initiatives (~21% of FY2025 GP) |

The analysis changed the FY2026 plan in two ways: media budget was reallocated from Marketplace to the app
rather than increased, and the acquisition target was reduced in favour of a retention programme.

## What I would do differently

- **Instrument the source earlier.** Two weeks were spent on defects that a source-system constraint would
  have prevented. Next time, the quality gate goes into the pipeline, not the analysis.
- **Model marketing spend per acquisition channel.** Spend was only available at region level, which
  limited CAC analysis to a blended figure. That is an instrumentation gap, not a modelling one.
- **Define "active customer" before building anything.** Two definitions were in circulation (ordered in the
  period vs ordered at all), and resolving that late cost a day of rework.

---

## Technical highlights for interview discussion

| Topic | What to ask me about |
|---|---|
| Window functions | Cohort month-index calculation, RFM quintiles, running totals and moving averages |
| Data quality | The assertion pack in `01_data_cleaning.sql` and the reconciliation approach |
| Dimensional modelling | Why order-line grain, why no bidirectional relationships, why unknown members |
| DAX | `SAMEPERIODLASTYEAR` vs `DATEADD`, retention measures with `INTERSECT`, why rates use `DIVIDE` |
| Performance | Precomputing RFM in SQL rather than DAX; avoiding `SUMX` on the fact table |
| Communication | The read-out strip on each page and the one-page executive summary |
| Commercial judgement | Why the Marketplace recommendation is a margin fix, not a revenue push |

---

## Numbers I can defend in an interview

| Claim | How it is proved |
|---|---|
| Revenue is $23.69M over three years | `SUM(realized_sales)` on 137,240 clean lines |
| 2.20% of raw lines were defective | Defect register in `01_data_cleaning.sql` §1 vs clean count |
| Electronics margin is 10.2% | Category aggregation of gross profit over realised sales |
| Discounting above 25% is value-destructive | Margin by discount band, six bands, monotonic decline |
| Retention is 38.0% | Intersection of FY2024 and FY2025 buyer sets |
| Champions are 32.8% of revenue | RFM segment revenue / total lifetime revenue |
| Marketplace ROAS fell 40% | Media spend and revenue by channel and year |

---

## Reflection

The technical work was maybe 40% of the engagement. The other 60% was deciding what to measure, arguing
about definitions, proving the numbers were right, and making the findings small enough to act on.

The most valuable artefact in this repository is not the dashboard. It is the reconciliation table and the
KPI glossary — because they are what made the dashboard trusted enough to change a decision.
