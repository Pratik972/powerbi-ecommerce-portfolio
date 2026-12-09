# Visualization Plan

**Report:** Power E-commerce Analytics · **Pages:** 5 · **Model:** `NorthPeak` (semantic model `Model`)
**Canvas:** 1600 × 1036 (16:10) · **Theme:** NorthPeak Corporate (navy `#0B1F3A`, accent teal `#00A88F`,
alert red `#D9534F`, warning amber `#E8A33D`)

Every page is written by `scripts/05_build_pbip.py`. Change the spec in that script, not the TMDL or PBIR
files, or the next build overwrites the edit.

---

## Design principles

1. **One question per page.** Each page states the question it settles. A visual that does not help answer
   it is not on the page.
2. **KPI band first.** Five cards at the top of every page, so the reader gets the answer before the
   evidence.
3. **One filter bar, in the same place on every page.** Year, region, category and channel are set once and
   carry across the report (see below).
4. **Colour means something.** Blue is revenue, teal is profit, amber is a watch item, red is risk. Colour
   is never decoration.
5. **Readable at 100%.** Chart labels on, axis titles off, no gridline clutter, and money scaled once by the
   visual so a card reads `$23.69M` and a table keeps the exact cents.

---

## Filter bar

Four dropdown slicers sit under the page title, in the same position on all five pages. Each one is a card
the same width as a KPI card, with the field name as a small label above the dropdown. The scope note takes
the fifth card column at the right of the bar, so the bar and the KPI row share one grid.

| Slicer | Field | Why it is there |
|---|---|---|
| Year | `DimDate[year]` | Separates the three-year view from FY2025 alone |
| Region | `DimRegion[region]` | Answers "is this a market problem or a global one" |
| Category | `DimProduct[category]` | Drives the product mix story on pages 1, 2 and 4 |
| Channel | `FactSales[channel]` | Marketplace margin is the structural issue in this business |

Rules the build enforces:

- The field name is the slicer header, not the visual title. Power BI does not draw a container title on a
  slicer, so a title-only slicer renders as a bare `All` with no label. That is the fault the first build
  had, and the header is the fix.
- All four are multi-select, so two regions or two categories can be compared side by side.
- Dropdown mode, because a vertical list of six regions plus ten RFM segments would eat the page.
- Each field is one sync group (`sync/DimDate/year` and so on), so a selection made on page 1 still holds
  when the reader moves to page 5.
- The build fails if a page is missing a slicer, so the bar cannot drift between pages.

Slicers filter every visual on the page, with one honest exception: the RFM table and the
RFM donut come from the `CustomerRFM` snapshot, which has no path from the product or
channel dimension, so they keep showing lifetime segments when a category or channel is
selected.

The cards follow the filter, which is what a live report should do. The scope note at the
right of the bar (`NorthPeak Commerce · FY2023 – FY2025 · All figures in USD`) tells the
reader what the numbers are before any filter is applied.

---

## Page 1: Executive Overview

**Audience:** CEO, CFO, board · **Screenshot:** `assets/dashboard_screenshots/01_executive_overview.png`

**Business objective**
Give the executive team one screen that answers "how are we doing, and where is the value?" without
opening another page.

**KPI cards (unfiltered, three years)**

| Card | Measure | Value |
|---|---|---|
| Net Revenue (3 yr) | `[Total Sales]` | $23.69M |
| Gross Profit | `[Gross Profit]` | $4.58M |
| Orders | `[Total Orders]` | 82K |
| Active Customers | `[Active Customers]` | 39K |
| Revenue per Customer | `[Revenue per Customer]` | $610.58 |

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Net revenue by month | Line | `DimDate[year_month]` × `[Total Sales]` |
| Revenue by category | Donut | `DimProduct[category]` × `[Total Sales]` |
| Revenue by region | Horizontal bar | `DimRegion[region]` × `[Total Sales]` |
| Revenue vs profit by year | Column | `DimDate[year]` × `[Total Sales]`, `[Gross Profit]` |
| RFM segments | Table | segment, `[Customers]`, `[RFM Revenue]`, `[Revenue Share %]` |

**Insight delivered**
Electronics is 54% of revenue but 10% margin, so the category mix carries the profit story. Five Champions
customers in every hundred hold a third of lifetime revenue. FY2025 revenue is $9.57M of the $23.69M total,
which is why the card labels state the window they cover.

**Questions answered**
- How much have we grown, and how fast? → monthly trend, year columns
- Are we profitable? → gross profit card, revenue vs profit
- Where does the money come from? → category donut, region bars
- Who are the best customers? → RFM table

---

## Page 2: Sales Performance

**Audience:** CMO, Head of E-commerce · **Screenshot:** `assets/dashboard_screenshots/02_sales_performance.png`

**Business objective**
Explain the shape of revenue: trend, seasonality, category mix and what discount depth costs.

**KPI cards**

| Card | Measure | Value |
|---|---|---|
| Net Revenue | `[Total Sales]` | $23.69M |
| Orders | `[Total Orders]` | 82K |
| Average Order Value | `[Average Order Value]` | $288.81 |
| Discount Rate | `[Discount Rate %]` | 18.0% |
| Units Sold | `[Total Units]` | 270K |

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Monthly revenue and 3-month moving average | Line, two series | `year_month` × `[Total Sales]`, `[Sales Rolling 3M]` |
| Revenue by quarter | Column | `DimDate[quarter]` × `[Total Sales]` |
| Margin by discount band | Column | `FactSales[Discount Band]` × `[Profit Margin %]` |
| Revenue and profit by category | Column | `DimProduct[category]` × `[Total Sales]`, `[Gross Profit]` |
| Category performance | Table | category, sales, gross profit, margin, discount rate |

**Insight delivered**
Eighteen percent of the list price is given away on the average order, and the discount bands above 25%
return single-digit margin. Electronics carries the volume and the lowest margin in the same rows, which is
what the category table is there to show.

**Questions answered**
- Is the trend healthy? → month line and moving average
- When do we make money? → quarter columns
- What does discounting cost? → discount band margin
- Which category pays for the growth? → category columns and table

---

## Page 3: Customer Analytics

**Audience:** Head of Retention, CRM · **Screenshot:** `assets/dashboard_screenshots/03_customer_analytics.png`

**Business objective**
Show how well the business keeps customers and which segments deserve action now.

**KPI cards**

| Card | Measure | Value |
|---|---|---|
| Active Customers | `[Active Customers]` | 39K |
| Repeat Purchase Rate | `[Repeat Purchase Rate %]` | 50.5% |
| 12-Month Retention | `[Customer Retention %]` | 38.0% |
| LTV (24-month GP) | `[Customer Lifetime Value]` | $112.16 |
| Revenue per Customer | `[Revenue per Customer]` | $610.58 |

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Monthly active customers | Line | `year_month` × `[Active Customers]` |
| Revenue by acquisition channel | Horizontal bar | `DimCustomer[acquisition_channel]` × `[Total Sales]` |
| RFM segments | Table | segment, customers, revenue, share |
| Revenue share by RFM segment | Donut | `rfm_segment` × `[RFM Revenue]` |
| Revenue by customer segment | Horizontal bar | `DimCustomer[segment]` × `[Total Sales]` |
| Customers by acquisition channel | Horizontal bar | `acquisition_channel` × `[Active Customers]` |

**Insight delivered**
Half the base never buys twice. Cannot Lose Them (2,988 customers, $3.51M) and At Risk (5,178, $2.06M) hold
$5.57M of revenue that has gone quiet. Champions are 5,393 customers and $7.76M, which is why the segment
table and the donut share the middle of the page.

**Questions answered**
- Are customers coming back? → monthly active customers, repeat rate card
- Which customers matter most? → RFM table and donut
- Which channel brings the good ones? → revenue and customer count by channel
- What is a customer worth? → LTV card, revenue per customer card

---

## Page 4: Profitability Analysis

**Audience:** CFO, Finance, Pricing · **Screenshot:** `assets/dashboard_screenshots/04_profitability.png`

**Business objective**
Walk from gross sales to gross profit, and localise where margin leaks by channel, discount depth and
returns.

**KPI cards**

| Card | Measure | Value |
|---|---|---|
| Gross Profit | `[Gross Profit]` | $4.58M |
| Gross Margin | `[Profit Margin %]` | 19.4% |
| Marketplace Margin | `[Marketplace Margin %]` | 11.0% |
| Loss-making Lines | `[Loss-making Line %]` | 17.6% |
| Return Rate | `[Return Rate %]` | 7.2% |

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Gross sales to gross profit bridge | Column, stage order | `ProfitBridge[stage]` × `[Bridge Amount]` |
| Margin by channel | Horizontal bar | `FactSales[channel]` × `[Profit Margin %]` |
| Category profitability | Table | category, sales, gross profit, margin, loss-making lines |
| Loss-making lines by category | Horizontal bar | `category` × `[Loss-making Lines]` |
| Return rate by category | Horizontal bar | `category` × `[Return Rate %]` |
| Fulfillment cost by channel | Horizontal bar | `channel` × `[Fulfillment Cost %]` |

**Insight delivered**
Marketplace margin sits at 11.0% against 19.4% blended, so the channel, not the product, is where the money
goes. 24,126 order lines were sold below cost. Returns take 7.2% of net sales, and Electronics holds both the
largest revenue share and the largest count of loss-making lines.

**Questions answered**
- Where does the margin go? → bridge columns
- Which channel is structurally thin? → margin by channel
- What do returns and discounts cost? → return rate, fulfillment cost
- Which category is worth fixing first? → category profitability table

---

## Page 5: Regional Performance

**Audience:** Regional GMs, Supply Chain · **Screenshot:** `assets/dashboard_screenshots/05_regional_performance.png`

**Business objective**
Rank markets by revenue and margin, and explain divergence through fulfillment cost and channel mix.

**KPI cards (one per market, unfiltered)**

| Card | Measure | Value |
|---|---|---|
| North America | `[Revenue North America]` | $8.23M |
| Europe | `[Revenue Europe]` | $6.63M |
| APAC | `[Revenue APAC]` | $5.50M |
| LATAM | `[Revenue LATAM]` | $1.94M |
| MEA | `[Revenue MEA]` | $1.39M |

The five cards add up to the $23.69M on page 1. The 39 unmapped lines ($5,595, 0.02% of revenue) are shown
in the region charts and table on purpose, labelled `Unmapped`, rather than dropped from the model.

**Visuals**

| Visual | Type | Fields |
|---|---|---|
| Revenue and profit by region | Column | `DimRegion[region]` × `[Total Sales]`, `[Gross Profit]` |
| Margin by region | Horizontal bar | `region` × `[Profit Margin %]` |
| Regional scorecard | Table | region, sales, gross profit, margin, AOV, fulfillment cost % |
| Channel mix by region | Column, series = channel | `region` × `[Total Sales]` by `FactSales[channel]` |

**Insight delivered**
Europe carries the best margin (23.2%), APAC the thinnest of the large markets (15.6%), and LATAM pays 3.2%
of revenue in fulfillment against 1.2% in North America at a 10.7% margin. Marketplace is thin in every
region, so this is structural, not local.

**Questions answered**
- Which markets earn? → region columns and scorecard
- Where is cost the problem? → fulfillment cost column in the table
- Is channel mix a regional issue? → channel mix columns

---

## 6. Layout pattern

```
┌──────────────────────────────────────────────────────────────────────────┐
│ Page title                                                               │
│ Page subtitle                                                            │
├───────────────────────┬──────────────────────────────────────────────────┤
│ [Year] [Region] [Category] [Channel]      scope note, right aligned       │
│ Year  ▾ │Region ▾ │Category│Channel ▾│  scope note, right aligned       │
├─────────┼─────────┼─────────┼─────────┼──────────────────────────────────┤
│  KPI 1  │  KPI 2  │  KPI 3  │  KPI 4  │  KPI 5                           │
├─────────┴──────────────┬────────┴─────────────────────────────────────────┤
│ Primary trend visual   │ Secondary comparison                             │
├────────────────────────┼──────────────────────────────────────────────────┤
│ Detail table           │ Supporting chart                                 │
├────────────────────────┴──────────────────────────────────────────────────┤
│ Full width chart or table, to the bottom margin                           │
└──────────────────────────────────────────────────────────────────────────┘
```

Grid: 40 px page margin, 16 px gutters, five 291 px cards across a 1520 px content band, and 8 px between
every band. The filter bar, the card row and the chart bands sit on the same column edges on every page, so a
reader moving between pages does not have to re-find anything. A split row is always 920 plus 584, never a
third width, so the same vertical line runs down all five pages.

Four rules keep the pages calm:

- One inset. Every card holds its content 12 px from its own edge, so titles, KPI values and table headers all
  start on the same inner line.
- Every KPI tile is a label plus a number. The label is a separate small text object directly above the tile,
  centred on the same column, because a card visual does not draw its own title. The value sits under the
  label at 30 pt.
- A legend only when it earns its space. A chart with one series has no legend, because the legend would just
  repeat the title; the donut keeps one, because there it is the category key.
- Bars rank by value. Region, category, channel, segment and RFM charts sort descending, so the reader meets
  the largest bar first. Year, quarter, discount band and bridge stage keep their own order, because that
  order carries meaning.

---

## 7. Interactions

| Interaction | What happens | Status |
|---|---|---|
| Filter bar | Four synced slicers filter every visual on the page | Built |
| Sync slicers | Selection carries across pages 1 to 5 | Built |
| Cross-filtering | Clicking a bar, slice or table row filters the rest of the page | Built (Power BI default) |
| Drill-down | Date visuals hold the month hierarchy under the year | Built (default hierarchy off, `year_month` is a single column) |
| Drill-through pages | Order and product detail pages | Not built |
| Bookmarks | Revenue and profit view toggles | Not built |
| Custom tooltip pages | Hover card with revenue, margin, orders | Not built |
| Row-level security | Regional GMs see only their market | Not built, designed in `docs/` |

The last four are honest gaps, not oversights: each one needs a second data grain or a role assignment that
the sample model does not carry yet.

---

## 8. Build checklist

| # | Item | Status |
|---|---|---|
| 1 | Date table marked, relationships single-direction | Done |
| 2 | Measures in a dedicated `_Measures` table with display folders | Done |
| 3 | Five KPI cards per page | Done |
| 4 | Synced filter bar on every page, enforced at build time | Done |
| 5 | Money scaled once by the visual, exact cents in tables | Done |
| 6 | Every visual field checked against the model at build time | Done |
| 7 | Screenshots re-exported after the last restyle | Pending, needs a Power BI Desktop export |
| 8 | Region format set to English (United States) before export | Manual step, per file |
| 9 | Alt text on every visual | Not built |
| 10 | Mobile layout | Not built |
| 11 | Row-level security roles for regional GMs | Phase 2 |
