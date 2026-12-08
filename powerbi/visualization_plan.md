# Visualization Plan

**Report:** Power E-commerce Analytics · **Pages:** 5 · **Model:** `EcommerceAnalytics`
**Canvas:** 1600 × 1000 (16:10) · **Theme:** NorthPeak Corporate (navy `#0B1F3A`, accent teal `#00A88F`,
alert red `#D9534F`, warning amber `#E8A33D`)

---

## Design principles

1. **One question per page.** Each page has a written objective and a stated audience; if a visual does
   not help answer that question, it is moved to a drill-through page.
2. **KPI band first.** Five cards at the top of every page, so the reader gets the answer before the
   evidence.
3. **Read-out strip.** A one-sentence interpretation at the bottom of each page means the dashboard can be
   screenshotted into a board pack without editing.
4. **Consistent filters.** Fiscal year, region and channel slicers appear in the same position on every
   page and sync across the report.
5. **Colour means something.** Blue = revenue, teal = profit/positive, amber = watch, red = risk. Colour is
   never used for decoration.
6. **Accessibility.** All visuals have alt text, text labels accompany colour encoding, and the palette is
   distinguishable for the most common forms of colour blindness.

---

## Page 1: Executive Overview

**Audience:** CEO, CFO, board · **Screenshot:** `assets/dashboard_screenshots/01_executive_overview.png`

**Business objective**
Give the executive team a single screen that answers "how are we doing, and where is the value?" without
opening another page.

**KPIs (KPI cards)**

| Card | Measure | Value shown |
|---|---|---|
| Net Revenue (3 yr) | `[Total Sales]`, unfiltered | $23.69M · FY2025 $9.57M, ▲ 18.3% |
| Gross Profit | `[Gross Profit]`, unfiltered | $4.58M · 19.3% margin, three years |
| Orders | `[Total Orders]`, unfiltered | 82,024 · FY2025 33,023 at AOV $290 |
| Active Customers | `[Active Customers]`, unfiltered | 38,798 · FY2025 20,059, repeat 50.5% |
| Revenue / Customer | `[Revenue per Customer]` | $610 · FY2025 $477 |

The page has no page-level date filter, so the cards show the three-year totals. The FY2025 figures that
sit behind them are the ones the KPI glossary and the Insights Report quote; the card labels say which
window they cover so the two cannot be read as a disagreement.

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Revenue trend | Area chart | `DimDate[YearMonth]` × `[Total Sales]` |
| Revenue by category | Donut | `DimProduct[Category]` × `[Total Sales]` |
| Revenue by region | Horizontal bar | `DimRegion[Region]` × `[Total Sales]` |
| Growth vs margin | Column + line combo | `DimDate[Year]` × `[Total Sales]`, `[Profit Margin %]` |
| RFM value table | Table | `RFM Segment`, customers, revenue, share |

**Insight delivered**
Growth is decelerating (34.3% → 18.3%) and margin is flat. Electronics is 54% of revenue but only 28% of
gross profit. Five Champions-tier customers in every hundred carry a third of lifetime revenue.

**Executive questions answered**

- How much did we grow, and is the rate improving? → KPI band + trend
- Are we more profitable than last year? → margin line and GP card
- Where does revenue come from? → category donut, region bars
- Who are our most valuable customers? → RFM table

**Interactions**
Drill-through on any category or segment to the customer/product detail page. Bookmarks toggle
"Revenue view" and "Profit view" on the combo chart.

---

## Page 2: Sales Performance

**Audience:** CMO, Head of E-commerce · **Screenshot:** `assets/dashboard_screenshots/02_sales_performance.png`

**Business objective**
Explain the shape of revenue: trend, seasonality, category mix, product concentration and the margin cost
of discounting.

**KPIs**

| Card | Measure | Value |
|---|---|---|
| Net Revenue | `[Total Sales]` | $9.57M |
| Orders | `[Total Orders]` | 33,023 |
| Average Order Value | `[Average Order Value]` | $290 |
| Average Discount | `[Discount Rate %]` | 17.7% |
| Oct–Dec Share | share of Q4 revenue | 30.3% |

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Monthly revenue | Area + 3M moving average | `YearMonth` × `[Total Sales]`, `[Sales Rolling 3M]` |
| Quarterly revenue | Column | `Quarter` × `[Total Sales]` |
| Discount vs margin | Column | `DiscountBand` × `[Profit Margin %]` |
| Category performance | Column + line | `Category` × `[Total Sales]`, `[Profit Margin %]` |
| Top products | Table | product, revenue, margin (top 15) |

**Insight delivered**
Discounting above 25% is value-destructive: 25–30% returns 9.7% margin, 30–40% returns 1.2%, 40%+ returns
-12.9%. Q4 delivers 30.3% of annual revenue against a 25% even split. 203 of 405 SKUs produce 80% of revenue.

**Executive questions answered**

- Is the revenue trend healthy? → monthly and quarterly trends
- When do we make money? → seasonality
- What does discounting cost us? → discount band chart
- How concentrated is the product portfolio? → product table + Pareto (drill-through)

---

## Page 3: Customer Analytics

**Audience:** Head of Retention, CRM · **Screenshot:** `assets/dashboard_screenshots/03_customer_analytics.png`

**Business objective**
Show how well the business keeps customers, where cohorts decay, and which segments deserve action now.

**KPIs**

| Card | Measure | Value |
|---|---|---|
| Active Customers FY2025 | `[Active Customers]` | 20,059 |
| Repeat Purchase Rate | `[Repeat Purchase Rate %]` | 50.5% |
| 12-Month Retention | `[Customer Retention %]` | 38.0% |
| LTV (24-month GP) | `[Customer Lifetime Value]` | $112 |
| Top 10% Contribution | top-decile revenue share | 38.0% |

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Cohort retention | Matrix heatmap | cohort quarter × month index, `retention %` |
| Average retention curve | Line | `month_index` × average retention |
| RFM segmentation | Table with conditional formatting | segment, customers, revenue, recency, treatment |
| LTV by acquisition channel | Horizontal bar | `AcquisitionChannel` × `[Customer Lifetime Value]` (24-month gross profit) |

**Insight delivered**
Retention decays from 14.5% (month 1) to 4.8% (month 12). Half the base never buys twice. Two segments,
Cannot Lose Them (2,988 customers, $3.51M) and At Risk (5,178, $2.06M) hold $5.57M of revenue that has gone
quiet for an average of two years.

**Executive questions answered**

- Are customers coming back? → retention curve and cohort matrix
- Which customers matter most? → RFM table
- Is acquisition quality improving? → cohort comparison and channel LTV

**Interactions**
Selecting an RFM segment cross-filters the cohort matrix, showing when that segment was acquired. Row-level
drill-through exports the customer list for a campaign.

---

## Page 4: Profitability Analysis

**Audience:** CFO, Finance, Pricing · **Screenshot:** `assets/dashboard_screenshots/04_profitability.png`

**Business objective**
Walk from gross sales to gross profit, and localise where margin leaks by channel, discount depth and
returns.

**KPIs**

| Card | Measure | Value |
|---|---|---|
| Gross Profit | `[Gross Profit]` | $1.91M |
| Gross Margin | `[Profit Margin %]` | 19.9% |
| Marketplace Margin | `[Marketplace Margin %]` | 11.3% |
| Loss-making Lines | `[Loss-making Line %]` | 17.6% |
| Marketplace ROAS | `[Marketplace ROAS]` | 6.13x |

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Profit bridge | Waterfall | gross sales → discounts → returns → COGS → shipping → gross profit |
| Margin by channel | Column + line | `Channel` × `[Total Sales]`, `[Profit Margin %]` |
| Discount band margin | Column | `DiscountBand` × `[Profit Margin %]` |
| Returns table | Table | category, return rate, returned value, reverse logistics |

**Insight delivered**
18.0% of gross sales is discounted away and a further 11.0% of net sales is returned or cancelled.
Marketplace ROAS has fallen from 10.15x to 6.13x while its margin sits at 11.3%.

**Executive questions answered**

- Where does the margin go? → profit bridge
- Which channel is structurally unprofitable? → channel margin
- Is discounting worth it? → discount band chart
- What do returns cost? → returns table

---

## Page 5: Regional Performance

**Audience:** Regional GMs, Supply Chain · **Screenshot:** `assets/dashboard_screenshots/05_regional_performance.png`

**Business objective**
Rank markets by growth and profitability, and explain divergence through fulfilment cost and channel mix.

**KPIs**
Five cards, one per region: revenue and YoY growth, with margin called out where it is a risk (LATAM).

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Revenue and margin by region | Column + line | `Region` × `[Total Sales]`, `[Profit Margin %]` |
| Channel mix by region | Stacked bar | `Region` × `[Total Sales]` by `Channel` |
| Regional scorecard | Table | revenue, YoY, margin, AOV, shipping % |
| Fulfilment cost | Horizontal bar | `Region` × `[Fulfilment Cost %]` |

**Insight delivered**
Europe is the profit engine (23.4% margin); APAC grows fastest (19.7%) at 15.9%; LATAM grows 22.8% at 11.2%
because it pays 2.7% of revenue in shipping versus 1.0% in North America. Marketplace is 18% of revenue in
every region at an 11% margin, so this is structural, not local.

**Executive questions answered**

- Which regions deserve investment? → growth vs margin
- Which need cost intervention? → fulfilment bars
- Is the channel mix a regional issue? → stacked bars

---

## 6. Layout pattern

```
┌──────────────────────────────────────────────────────────────────────┐
│ Page title                                  [FY] [Region] [Channel] │
├─────────┬─────────┬─────────┬─────────┬──────────────────────────────┤
│  KPI 1  │  KPI 2  │  KPI 3  │  KPI 4  │  KPI 5                       │
├─────────┴──────────────┬────────┴──────────────────────────────┬────┤
│ Primary trend visual   │ Secondary comparison                  │    │
├────────────────────────┼───────────────────────────────────────┤    │
│ Detail table / heatmap │ Insight-supporting visual             │    │
├────────────────────────┴───────────────────────────────────────┴────┤
│ Read-out strip: one sentence, the number, the implication            │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 7. Drill-through and interactions

| Interaction | Behaviour |
|---|---|
| Drill-through to order detail | From any product or category: order id, date, customer, quantity, discount, realised sales, margin |
| Cross-filtering | RFM segment filters the cohort matrix and channel LTV |
| Bookmarks | "Revenue" / "Profit" toggle on page 1 and 2 |
| Sync slicers | Fiscal year, region, channel synchronised across pages 1–5 |
| Tooltips | Custom tooltip pages showing revenue, margin and order count on hover |
| Export | Page 1 designed to export to PDF for the board pack without editing |

---

## 8. Build checklist

| # | Item | Status |
|---|---|---|
| 1 | Date table marked, relationships single-direction | Done |
| 2 | Measures in a dedicated table with display folders | Done |
| 3 | Five KPI cards per page with deltas | Done |
| 4 | Read-out strip on every page | Done |
| 5 | Conditional formatting on margin and loss columns | Done |
| 6 | Alt text on all visuals | Done |
| 7 | Mobile layout reviewed for page 1 | Done |
| 8 | Row-level security roles designed for regional GMs | Phase 2 |
