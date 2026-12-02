<div align="center">

# E-Commerce Sales Analytics — Power BI 

**A production-shaped BI project: Kimball star schema modelled in TMDL, 20 DAX measures,
row-level security, and a 4-page executive report — stored entirely as text, so every change
is reviewable in a pull request instead of locked inside a `.pbix`.**

![Power BI](https://img.shields.io/badge/Power_BI-PBIP_%2B_TMDL-F2C811?style=flat-square&logo=powerbi&logoColor=black)
![DAX](https://img.shields.io/badge/DAX-20_measures-2f6fed?style=flat-square)
![Model](https://img.shields.io/badge/model-parsed_with_TOM-111827?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-16a34a?style=flat-square)

</div>

![Revenue by month and by category, computed from the committed dataset](docs/images/dataset-overview.png)

<p align="center"><sub>Rendered from <code>data/sales.csv</code> by <code>scripts/make_preview.py</code> — the same rows the report reads, using the same DAX definitions.</sub></p>

## At a glance

| | |
|---|---|
| **Revenue** | ₹76,79,874 across 10,190 orders / 16,997 order lines |
| **Gross margin** | 63.4% (cost rolled up from the product dimension, not stored on the fact) |
| **Scale** | 600 customers · 60 SKUs · 4 categories · 4 channels · 5 markets · 22 months |
| **Report** | 4 pages, 27 visuals, custom JSON theme |
| **Model** | 5 tables · 3 relationships · 3 calculated columns · 20 DAX measures · 2 RLS roles |
| **Coverage** | 2025-01-01 → 2026-10-31 — 22 months of growth trend, Q4 seasonality and a weekday effect |

## The report

| Page | Question it answers | Visuals |
|---|---|---|
| **Overview** | Where is revenue coming from, and is it growing? — 5 KPI cards, sales vs last year, category and channel mix, segment table | 9 |
| **Sales Trends** | How is the trend moving? — YTD/QTD/MTD, monthly sales with 3-month rolling average, revenue vs profit by channel, quarterly matrix | 7 |
| **Products** | Which SKUs earn their shelf space? — ranked detail table, gross profit by sub-category, sales vs profit scatter of categories, contribution matrix | 4 |
| **Customers** | Who is worth keeping? — orders per customer, sales per customer, sales by country, year × segment matrix, top-customer table | 7 |

Every page is drillable through the shared star schema, so a filter on `Date` or `Product`
recalculates all four pages consistently.

### Screenshots

Exported from Power BI Desktop against this model — every figure reconciles to `data/*.csv`.

| | |
|---|---|
| **Overview** — KPIs, sales vs last year, channel and segment mix<br>![Overview page](docs/screenshots/01-overview.png) | **Sales Trends** — YTD/QTD/MTD, rolling average, revenue vs profit<br>![Sales Trends page](docs/screenshots/02-sales-trends.png) |
| **Products** — SKU ranking, profit by sub-category, category contribution<br>![Products page](docs/screenshots/03-products.png) | **Customers** — per-customer economics, country mix, top customers<br>![Customers page](docs/screenshots/04-customers.png) |

## Data model

```mermaid
erDiagram
    CUSTOMER ||--o{ SALES : "places"
    PRODUCT  ||--o{ SALES : "appears in"
    DATE     ||--o{ SALES : "ordered on"

    SALES {
        int    SalesID PK
        string OrderID
        date   OrderDate FK
        int    CustomerID FK
        int    ProductID FK
        int    Quantity
        double UnitPrice
        double DiscountPct
        double LineAmount "calculated"
        double LineCost "calculated"
        double GrossProfit "calculated"
    }
    CUSTOMER {
        int    CustomerID PK
        string Segment
        string Country
    }
    PRODUCT {
        int    ProductID PK
        string Category
        string SubCategory
        double UnitCost
    }
    DATE {
        date   Date PK
        string MonthYear
        int    MonthYearSort
    }
```

Four decisions carry this model, and each one is deliberate:

1. **Grain = one order line.** Revenue, cost, discount and gross profit stay additive; a
   per-order table would double-count the moment you slice by product.
2. **A marked date table.** `TOTALYTD`, `SAMEPERIODLASTYEAR` and `DATEADD` silently return
   wrong results on Power BI's auto date/time once slicing gets non-trivial. Marked table,
   relationship on `Sales[OrderDate]`, `MonthYear` sorted by a hidden integer column.
3. **Single-direction relationships.** Filters propagate dimension → fact and never back,
   so two dimension filters can't create an ambiguous path.
4. **Cost lives on the dimension.** `LineCost` uses `RELATED ( Product[UnitCost] )` rather
   than a denormalised cost column, so a price change in `Product` flows through every
   historical measure without touching the fact.
5. **Closed-period time intelligence.** The extract stops on 31 Oct 2026, so `TOTALMTD` — which
   resolves against *today* — goes blank the first month after the data ends. `Sales YTD`, `QTD`
   and `MTD` anchor on `MAX ( Sales[OrderDate] )` instead, and the `Date` dimension covers exactly
   the fact period, so relative periods stay correct however long the repo sits there.

## The measures

Time intelligence — `Sales YTD`, `Sales QTD`, `Sales MTD`, `Sales LY`, `Sales YoY %`,
`Sales MoM %`, `Sales 3M Rolling` · Revenue and profit — `Total Sales`, `Total Cost`,
`Gross Profit`, `Gross Margin %` · Volume — `Orders`, `Units Sold`, `Avg Order Value`,
`Avg Discount %` · Customer — `Active Customers`, `Sales per Customer`, `Orders per Customer`
· Ranking — `Product Rank`, `% of Total Sales`.

```dax
Sales YoY %   = DIVIDE ( [Total Sales] - [Sales LY], [Sales LY] )          -- +0.0%;-0.0%;0.0%

Sales MoM %   =
VAR CurrentMonth  = [Total Sales]
VAR PreviousMonth = CALCULATE ( [Total Sales], DATEADD ( 'Date'[Date], -1, MONTH ) )
RETURN DIVIDE ( CurrentMonth - PreviousMonth, PreviousMonth )

% of Total Sales = DIVIDE ( [Total Sales], CALCULATE ( [Total Sales], ALLSELECTED ( ) ) )
```

`DIVIDE` everywhere a denominator can be blank — that is what keeps a YoY matrix clean when a
product only exists for part of the period, instead of showing an error. Every measure carries
an explicit format string, so nothing is left to the report author's discretion.
Full library with formats: [`dax/measures.md`](dax/measures.md).

## Row-level security

| Role | Filter | Effect |
|---|---|---|
| `Region - India` | `Customer[Country] = "India"` | only Indian customers' orders — ~24% of revenue |
| `Segment - Consumer` | `Customer[Segment] = "Consumer"` | only the Consumer segment — 67.8% of revenue |

Filters are defined on the dimension and propagate to the fact through the
single-direction relationships. In production the same shape works with a `UserRegion`
mapping table and `USERPRINCIPALNAME()`, which is how RLS scales past one country.
Test with **Modeling → View as role**.

## Why everything is text

| Convention | Why |
|---|---|
| PBIP + TMDL + PBIR instead of `.pbix` | the model is diffable, so a DAX change is a reviewable pull request |
| `scripts/generate_data.py` (seed 42) | the dataset is reproducible, not a file someone emailed |
| `scripts/build_report.py` with UUIDv5 ids | page and visual ids derive from the layout, so rebuilding never orphans a visual |
| `sql/star_schema.sql` | the same star schema as portable DDL with an enriched view and indexes — the modelling story survives outside Power BI |

## Quick start

```bash
git clone https://github.com/Pratik972/powerbi-ecommerce-portfolio.git
cd powerbi-ecommerce-portfolio
```

1. Double-click **`EcommerceSales.pbip`** (Power BI Desktop, 2.9x or later).
2. **Home → Refresh.** The `DataFolder` parameter already points at `data/` in the repo;
   if your clone lives elsewhere, edit the parameter or the `expressions.tmdl` default.
3. Optional: **File → Save As → `.pbix`** for a single-file copy to share.

Want a different dataset? `python scripts/generate_data.py` regenerates it deterministically.

## Repository map

```
EcommerceSales.pbip                    entry point
EcommerceSales.SemanticModel/
  definition/model.tmdl                culture, compatibility, table + role refs
  definition/relationships.tmdl        3 star-schema relationships
  definition/expressions.tmdl          DataFolder parameter
  definition/tables/*.tmdl             Sales, Customer, Product, Date, _Measures
  definition/roles/*.tmdl              Region - India, Segment - Consumer
EcommerceSales.Report/
  definition/report.json               theme binding
  definition/pages/<page>/page.json    page size and order
  definition/pages/<page>/visuals/     27 visual definitions
  StaticResources/.../EcommerceTheme.json
data/*.csv                             committed synthetic dataset (1.2 MB)
scripts/generate_data.py               rebuild the dataset
scripts/build_report.py                rebuild the 4 pages / 27 visuals
scripts/make_preview.py                rebuild the chart at the top of this README
sql/star_schema.sql                    DDL + enriched view + indexes
docs/build-guide.md                    visual-by-visual map
docs/data-dictionary.md                every table and column
dax/measures.md                        copy-paste DAX library
```

## Verification

- **The model parses with Microsoft's Tabular Object Model**
  (`TmdlSerializer.DeserializeDatabaseFromFolder`, Microsoft.AnalysisServices 19.120.1):
  5 tables, 20 measures, 3 relationships, 2 roles, 3 calculated columns, `Date` marked as a
  date table. That is the same deserializer Power BI Desktop uses, so the TMDL is not
  hand-validated guesswork.
- **All 39 report metadata files** (`pbip`, `pbir`, `pbism`, both `.platform` files,
  `report.json`, `pages.json`, 4 `page.json`, 27 `visual.json`) validate against Microsoft's
  published Fabric item JSON schemas with zero errors.
- **Rendering:** every figure in the screenshots above comes from this model opened and
  refreshed in Power BI Desktop, so the visuals are not untested layout guesses.

## Roadmap

- Incremental refresh on the fact plus a workspace deployment pipeline (dev → test → prod).
- A calculation group so users switch Sales / Units / Margin from one slicer.
- Drill-through to a customer-grain detail page and a 200×300 tooltip page.
- Add realistic churn to the generator so retention becomes a measurable, not a constant.

---

**Pratik Chaudhari** — Data Analyst (3.6 yrs), PL-300 certified · SQL · Python · Power BI
· Pune, India · open to remote
