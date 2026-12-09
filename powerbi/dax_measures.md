# DAX Measure Library

**Model:** `EcommerceAnalytics` · **Fact:** `FactSales` (order-line grain) · **Date table:** `DimDate` (marked as date table)
**Measure table:** `_Measures` (all measures live here, organised into display folders)

> **What is shipped.** This document specifies the full library (71 measures). The openable project in
> [`NorthPeak/NorthPeak.pbip`](NorthPeak/NorthPeak.pbip) implements **54** of them, the ones the five
> pages use, with the same names and formulas. The rest (percentile contribution helpers, display
> helpers, `Customers Retained` variants) are documented for extension. `FactMarketingSpend` is keyed to
> the first day of each month (`month_start`) so monthly, quarterly and annual ROAS are exact; day-level
> slicing of media spend is deliberately not supported.

> **Design rules**
> 1. Every measure returns a scalar and is documented with its business definition.
> 2. Rates use `DIVIDE()` so a zero denominator returns blank rather than an error.
> 3. Time intelligence relies on `DimDate[Date]` being a contiguous, marked date table.
> 4. Revenue is `SUM(FactSales[RealizedSales])`; returns are already zeroed at the source.
> 5. Measures never reference a visual's filter context directly; they use `CALCULATE` explicitly.

---

## 1. Base measures (`_Measures\01 Base`)

```dax
Gross Sales = SUM ( FactSales[GrossSales] )

Discount Amount = SUM ( FactSales[DiscountAmount] )

Discount Rate % =
DIVIDE ( [Discount Amount], [Gross Sales] )

Net Sales = SUM ( FactSales[NetSales] )

Total Sales =
SUM ( FactSales[RealizedSales] )

Total Orders =
CALCULATE ( DISTINCTCOUNT ( FactSales[OrderID] ), FactSales[IsRealized] = TRUE )

Total Units =
SUM ( FactSales[Quantity] )

Order Lines =
COUNTROWS ( FactSales )

Average Order Value =
DIVIDE ( [Total Sales], [Total Orders] )

Lines per Order =
DIVIDE (
    CALCULATE ( COUNTROWS ( FactSales ), FactSales[IsRealized] = TRUE ),
    [Total Orders]
)

Average Selling Price =
DIVIDE ( [Total Sales], [Total Units] )
```

---

## 2. Profitability (`_Measures\02 Profit`)

```dax
COGS = SUM ( FactSales[COGS] )

Shipping Cost = SUM ( FactSales[ShippingCost] )

Reverse Logistics = SUM ( FactSales[ReverseLogisticsCost] )

Gross Profit = SUM ( FactSales[GrossProfit] )

Profit Margin % =
DIVIDE ( [Gross Profit], [Total Sales] )

Profit per Order =
DIVIDE ( [Gross Profit], [Total Orders] )

Fulfillment Cost % =
DIVIDE ( [Shipping Cost] + [Reverse Logistics], [Total Sales] )

Gross Margin pts vs LY =
VAR CurrentMargin = [Profit Margin %]
VAR PriorMargin =
    CALCULATE ( [Profit Margin %], SAMEPERIODLASTYEAR ( DimDate[Date] ) )
RETURN
    ( CurrentMargin - PriorMargin ) * 100

Loss-making Lines =
CALCULATE (
    COUNTROWS ( FactSales ),
    FactSales[GrossProfit] < 0
)

Loss-making Line % =
DIVIDE ( [Loss-making Lines], [Order Lines] )

Profit Destroyed by Loss-making Lines =
CALCULATE ( SUM ( FactSales[GrossProfit] ), FactSales[GrossProfit] < 0 )
```

---

## 3. Time intelligence (`_Measures\03 Time`)

```dax
Sales YTD =
TOTALYTD ( [Total Sales], DimDate[Date] )

Sales QTD =
TOTALQTD ( [Total Sales], DimDate[Date] )

Sales MTD =
TOTALMTD ( [Total Sales], DimDate[Date] )

Sales LY =
CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( DimDate[Date] ) )

Sales LM =
CALCULATE ( [Total Sales], PREVIOUSMONTH ( DimDate[Date] ) )

Sales MoM % =
VAR Current = [Total Sales]
VAR Prior   = [Sales LM]
RETURN
    DIVIDE ( Current - Prior, Prior )

Sales YoY % =
VAR Current = [Total Sales]
VAR Prior   = [Sales LY]
RETURN
    DIVIDE ( Current - Prior, Prior )

Orders YoY % =
VAR Current = [Total Orders]
VAR Prior   = CALCULATE ( [Total Orders], SAMEPERIODLASTYEAR ( DimDate[Date] ) )
RETURN
    DIVIDE ( Current - Prior, Prior )

AOV YoY % =
VAR Current = [Average Order Value]
VAR Prior   = CALCULATE ( [Average Order Value], SAMEPERIODLASTYEAR ( DimDate[Date] ) )
RETURN
    DIVIDE ( Current - Prior, Prior )

Sales Rolling 3M =
CALCULATE (
    [Total Sales],
    DATESINPERIOD ( DimDate[Date], MAX ( DimDate[Date] ), -3, MONTH )
)

Sales Rolling 12M =
CALCULATE (
    [Total Sales],
    DATESINPERIOD ( DimDate[Date], MAX ( DimDate[Date] ), -12, MONTH )
)

Sales 3M Moving Average =
AVERAGEX (
    DATESINPERIOD ( DimDate[Date], MAX ( DimDate[Date] ), -3, MONTH ),
    [Total Sales]
)

Latest Data Date =
MAX ( FactSales[OrderDate] )

Data Freshness (days) =
DATEDIFF ( [Latest Data Date], TODAY (), DAY )

Date Label =
FORMAT ( MAX ( DimDate[Date] ), "mmm yyyy" )
```

---

## 4. Customer measures (`_Measures\04 Customer`)

```dax
Active Customers =
CALCULATE (
    DISTINCTCOUNT ( FactSales[CustomerID] ),
    FactSales[IsRealized] = TRUE
)

New Customers =
CALCULATE (
    DISTINCTCOUNT ( FactSales[CustomerID] ),
    USERELATIONSHIP ( DimCustomer[CustomerID], FactSales[CustomerID] ),
    FactSales[OrderDate] = DimCustomer[FirstOrderDate]
)

Customers Active Prior Year =
CALCULATE (
    DISTINCTCOUNT ( FactSales[CustomerID] ),
    FILTER ( ALL ( DimDate ), DimDate[Year] = MAX ( DimDate[Year] ) - 1 )
)

Customers Retained =
VAR PriorYearCustomers =
    CALCULATETABLE (
        VALUES ( FactSales[CustomerID] ),
        FILTER ( ALL ( DimDate ), DimDate[Year] = MAX ( DimDate[Year] ) - 1 )
    )
VAR CurrentYearCustomers =
    CALCULATETABLE (
        VALUES ( FactSales[CustomerID] ),
        FILTER ( ALL ( DimDate ), DimDate[Year] = MAX ( DimDate[Year] ) )
    )
RETURN
    COUNTROWS ( INTERSECT ( PriorYearCustomers, CurrentYearCustomers ) )

Customer Retention % =
-- Shipped as one self-contained measure; both years are filtered to realised lines so
-- the KPI uses the same customer base as [Active Customers].
VAR Cur = MAX ( DimDate[Year] )
VAR Pri = Cur - 1
VAR PriorCust =
    CALCULATETABLE (
        VALUES ( FactSales[CustomerID] ),
        REMOVEFILTERS ( DimDate ),
        DimDate[Year] = Pri,
        FactSales[IsRealized] = TRUE
    )
VAR Retained =
    FILTER (
        PriorCust,
        CALCULATE (
            COUNTROWS ( FactSales ),
            REMOVEFILTERS ( DimDate ),
            DimDate[Year] = Cur,
            FactSales[IsRealized] = TRUE
        ) > 0
    )
RETURN
    DIVIDE ( COUNTROWS ( Retained ), COUNTROWS ( PriorCust ) )

Repeat Customers =
VAR TwoOrMoreOrders =
    FILTER (
        VALUES ( FactSales[CustomerID] ),
        CALCULATE ( DISTINCTCOUNT ( FactSales[OrderID] ), FactSales[IsRealized] = TRUE ) >= 2
    )
RETURN
    COUNTROWS ( TwoOrMoreOrders )

Repeat Purchase Rate % =
DIVIDE ( [Repeat Customers], [Active Customers] )

Customer Lifetime Value =
VAR AsOf = MAX ( DimDate[Date] )
VAR Window = DATESINPERIOD ( DimDate[Date], AsOf, -24, MONTH )
VAR WindowProfit = CALCULATE ( [Gross Profit], Window )
VAR WindowBuyers =
    CALCULATE (
        DISTINCTCOUNT ( FactSales[CustomerID] ),
        Window,
        FactSales[IsRealized] = TRUE
    )
RETURN
    DIVIDE ( WindowProfit, WindowBuyers )

Revenue per Customer =
DIVIDE ( [Total Sales], [Active Customers] )

Orders per Customer =
DIVIDE ( [Total Orders], [Active Customers] )

Avg Days Between Orders =
AVERAGEX (
    VALUES ( FactSales[CustomerID] ),
    VAR FirstOrder = CALCULATE ( MIN ( FactSales[OrderDate] ) )
    VAR LastOrder  = CALCULATE ( MAX ( FactSales[OrderDate] ) )
    VAR OrderCount = CALCULATE ( DISTINCTCOUNT ( FactSales[OrderID] ) )
    RETURN
        DIVIDE ( LastOrder - FirstOrder, OrderCount - 1 )
)

Top 100 Customers Revenue =
CALCULATE (
    [Total Sales],
    TOPN (
        100,
        SUMMARIZE ( FactSales, DimCustomer[CustomerID] ),
        [Total Sales],
        DESC
    )
)

Top Customer Contribution % =
DIVIDE ( [Top 100 Customers Revenue], [Total Sales] )
```

> **Note on percentile contribution.** A true "top 10% of customers" measure requires a customer rank
> column. It is materialised in SQL (`04_rfm_segmentation.sql`, top-10% band) and imported as
> `DimCustomer[RevenueDecile]`; grouping by that column gives an exact, fast answer on 38K customers.

---

## 5. RFM (`_Measures\05 RFM`)

RFM scores are materialised in SQL (`v_rfm_snapshot`) because row-by-row percentile scoring in DAX is slow
at 38K customers. The measures below expose the snapshot dynamically and re-derive the segment for
filtered date ranges.

```dax
Recency Days =
DATEDIFF (
    CALCULATE ( MAX ( FactSales[OrderDate] ), ALL ( DimDate ) ),
    [Latest Data Date],
    DAY
)

Frequency =
CALCULATE ( DISTINCTCOUNT ( FactSales[OrderID] ), ALL ( DimDate ) )

Monetary =
CALCULATE ( [Total Sales], ALL ( DimDate ) )

RFM Segment =
VAR R = SELECTEDVALUE ( DimCustomer[RScore] )
VAR F = SELECTEDVALUE ( DimCustomer[FScore] )
VAR M = SELECTEDVALUE ( DimCustomer[MScore] )
RETURN
    SWITCH (
        TRUE (),
        R <= 2 && F >= 4 && M >= 4, "Cannot Lose Them",
        R <= 2 && F >= 3,           "At Risk",
        R >= 4 && F >= 4 && M >= 4, "Champions",
        R >= 4 && F >= 3,           "Loyal Customers",
        R >= 3 && F >= 2,           "Potential Loyalist",
        R >= 4 && F = 1,            "New Customers",
        R = 3  && F = 1,            "Promising",
        R = 2  && F >= 2,           "Need Attention",
        R = 2  && F = 1,            "Hibernating",
        "Lost"
    )

Champions =
CALCULATE ( [Active Customers], DimCustomer[RFMSegment] = "Champions" )

-- Portfolio-level measure: the filter removes segment context on purpose, so it is a
-- single $5.57M figure. Never place it as a column in a per-segment table; it repeats
-- the same number on every row. Use [Revenue Share %] there instead.
At Risk Revenue =
CALCULATE (
    [Total Sales],
    DimCustomer[RFMSegment] IN { "At Risk", "Cannot Lose Them" }
)

At Risk Revenue % =
DIVIDE ( [At Risk Revenue], [Total Sales] )

-- Segment-context measure for RFM tables and bar charts.
Revenue Share % =
DIVIDE (
    [RFM Revenue],
    CALCULATE ( [RFM Revenue], REMOVEFILTERS ( CustomerRFM[rfm_segment] ) )
)
```

---

## 6. Channel, region and operations (`_Measures\06 Commercial`)

```dax
Marketplace Sales =
CALCULATE ( [Total Sales], FactSales[Channel] = "Marketplace" )

Marketplace Margin % =
CALCULATE ( [Profit Margin %], FactSales[Channel] = "Marketplace" )

Marketplace Share % =
DIVIDE ( [Marketplace Sales], [Total Sales] )

Marketplace ROAS =
DIVIDE (
    [Marketplace Sales],
    CALCULATE ( SUM ( FactMarketingSpend[Spend] ), FactMarketingSpend[Channel] = "Marketplace" )
)

Blended ROAS =
DIVIDE ( [Total Sales], SUM ( FactMarketingSpend[Spend] ) )

Returned Lines =
CALCULATE ( COUNTROWS ( FactSales ), FactSales[IsReturned] = TRUE )

Return Rate % =
DIVIDE ( [Returned Lines], [Order Lines] )

Returned Value =
CALCULATE ( SUM ( FactSales[NetSales] ), FactSales[IsReturned] = TRUE )

Revenue per Region Rank =
RANKX ( ALL ( DimRegion[Region] ), [Total Sales],, DESC )

Promo Revenue % =
DIVIDE (
    CALCULATE ( [Total Sales], FactSales[IsPromoPeriod] = TRUE ),
    [Total Sales]
)
```

---

## 7. Formatting and UX helpers (`_Measures\07 Display`)

```dax
KPI Revenue =
FORMAT ( [Total Sales], "$#,##0,.0K" )

KPI Growth =
VAR Change = [Sales YoY %]
VAR Arrow  = IF ( Change >= 0, "▲", "▼" )
RETURN
    Arrow & " " & FORMAT ( ABS ( Change ), "0.0%" )

Margin Flag =
SWITCH (
    TRUE (),
    [Profit Margin %] < 0.10, "Margin risk",
    [Profit Margin %] < 0.20, "Watch",
    "Healthy"
)

Title Dynamic =
"Revenue performance · " & [Date Label]
```

---

## 8. Measure catalogue

| Folder | Measures | Count |
|---|---|---:|
| 01 Base | Gross Sales, Discount Amount, Discount Rate %, Net Sales, Total Sales, Total Orders, Total Units, Order Lines, AOV, Lines per Order, Average Selling Price | 11 |
| 02 Profit | COGS, Shipping, Reverse Logistics, Gross Profit, Profit Margin %, Profit per Order, Fulfillment Cost %, Margin pts vs LY, Loss-making Lines, Loss-making %, Profit Destroyed | 11 |
| 03 Time | YTD, QTD, MTD, LY, LM, MoM %, YoY %, Orders YoY %, AOV YoY %, Rolling 3M, Rolling 12M, 3M Moving Avg, Latest Date, Freshness, Date Label | 15 |
| 04 Customer | Active, New, Active Prior Year, Retained, Retention %, Repeat Customers, Repeat Rate %, CLV, Revenue per Customer, Orders per Customer, Days Between Orders, Top 100, Top Contribution % | 13 |
| 05 RFM | Recency, Frequency, Monetary, RFM Segment, Champions, At-risk Revenue, At-risk %, Revenue Share % | 8 |
| 06 Commercial | Marketplace Sales/Margin/Share/ROAS, Blended ROAS, Returned Lines, Return Rate %, Returned Value, Region Rank, Promo % | 10 |
| 07 Display | KPI Revenue, KPI Growth, Margin Flag, Dynamic Title | 4 |
| **Total** | | **71** |

---

## 9. Performance notes

- All measures are aggregate-first; no `SUMX` over the 137K-row fact table appears in a page-level visual.
- `Total Orders` uses `DISTINCTCOUNT` on an integer surrogate key, not on a string, to keep the
  aggregation fast. It carries the `IsRealized = TRUE` filter because revenue does: without it AOV is
  realised revenue divided by cancelled orders too, and the dashboard reports 35,096 FY2025 orders at
  $273 rather than the 33,023 at $290 the KPI glossary publishes.
- Money measures are formatted `$#,0.00` and the scaling is left to the visual's **Display units**.
  Power BI can scale in two places, trailing commas in the format string and Display units, and it
  applies both when Display units is on Auto: a `$#,##0.00,,M` model format printed `$23.69,,MM` on the
  KPI cards. Scaling commas are valid only with Display units set to Custom or None. Cards and value
  axes therefore read `$23.69M` and tables keep the exact cents.
- Group separators follow the **client's** regional settings, so an `en-IN` machine prints `$77,61,264`
  inside tables. Set File > Options and settings > Options > Current file > Regional settings >
  *Default format string locale* to English (United States) before exporting screenshots.
- The date table is marked as the model date table so `TOTALYTD` and `SAMEPERIODLASTYEAR` behave correctly
  even when a visual filters a single year.
- `Repeat Customers` and `Customers Retained` iterate over customers (38K), not order lines, and are used
  only on the Customer page.
- RFM is precomputed in SQL; the DAX version exists for ad-hoc date ranges, not for page rendering.
