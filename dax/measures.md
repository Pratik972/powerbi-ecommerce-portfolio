# DAX measures

All measures live in the `_Measures` table. Format string is shown after each.
Copy-paste ready for the TMDL view or the formula bar.

```dax
Total Sales = SUM ( Sales[LineAmount] )                 -- "₹"#,0
Total Cost = SUM ( Sales[LineCost] )                    -- "₹"#,0
Gross Profit = [Total Sales] - [Total Cost]             -- "₹"#,0
Gross Margin % = DIVIDE ( [Gross Profit], [Total Sales] )   -- 0.0%

Orders = DISTINCTCOUNT ( Sales[OrderID] )               -- #,0
Units Sold = SUM ( Sales[Quantity] )                    -- #,0
Avg Order Value = DIVIDE ( [Total Sales], [Orders] )    -- "₹"#,0

Active Customers = DISTINCTCOUNT ( Sales[CustomerID] )  -- #,0
Sales per Customer = DIVIDE ( [Total Sales], [Active Customers] )   -- "₹"#,0
Avg Discount % = AVERAGE ( Sales[DiscountPct] )         -- 0.0%
```

## Time intelligence (requires the marked `Date` table)

The dataset is a **closed extract** (last transaction 2026-10-31), so the period measures anchor on
the last order date instead of on `TODAY()`. `TOTALMTD`/`TOTALQTD`/`TOTALYTD` resolve against the
machine clock and return blank the month after an extract ends — this shape cannot go stale.

```dax
-- Used by the Overview line chart, where each row is one month and the shift is exact.
Sales LY = CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )   -- "₹"#,0

Sales YoY % =
-- Like-for-like: this year's YTD vs the same calendar window last year. A card has no
-- row context, so SAMEPERIODLASTYEAR on a bare card compares two unequal windows and
-- reports nonsense (+148% here). The YTD comparison is the number a CFO would repeat.
VAR AsOfDate = CALCULATE ( MAX ( Sales[OrderDate] ), REMOVEFILTERS ( 'Date' ) )
VAR CurrentStart = DATE ( YEAR ( AsOfDate ), 1, 1 )
VAR PriorStart = DATE ( YEAR ( AsOfDate ) - 1, 1, 1 )
VAR PriorEnd = DATE ( YEAR ( AsOfDate ) - 1, MONTH ( AsOfDate ), DAY ( AsOfDate ) )
VAR CurrentYTD = CALCULATE ( [Total Sales], 'Date'[Date] >= CurrentStart, 'Date'[Date] <= AsOfDate )
VAR PriorYTD = CALCULATE ( [Total Sales], 'Date'[Date] >= PriorStart, 'Date'[Date] <= PriorEnd )
RETURN DIVIDE ( CurrentYTD - PriorYTD, PriorYTD )   -- +0.0%;-0.0%;0.0%

Sales MoM % =
VAR CurrentMonth  = [Total Sales]
VAR PreviousMonth = CALCULATE ( [Total Sales], DATEADD ( 'Date'[Date], -1, MONTH ) )
RETURN DIVIDE ( CurrentMonth - PreviousMonth, PreviousMonth )     -- +0.0%;-0.0%;0.0%

Sales YTD =
VAR AsOfDate = CALCULATE ( MAX ( Sales[OrderDate] ), REMOVEFILTERS ( 'Date' ) )
VAR YearStart = DATE ( YEAR ( AsOfDate ), 1, 1 )
RETURN
    CALCULATE ( [Total Sales], 'Date'[Date] >= YearStart, 'Date'[Date] <= AsOfDate )   -- "₹"#,0

Sales QTD =
VAR AsOfDate = CALCULATE ( MAX ( Sales[OrderDate] ), REMOVEFILTERS ( 'Date' ) )
VAR QuarterStart = DATE ( YEAR ( AsOfDate ), 3 * INT ( ( MONTH ( AsOfDate ) - 1 ) / 3 ) + 1, 1 )
RETURN
    CALCULATE ( [Total Sales], 'Date'[Date] >= QuarterStart, 'Date'[Date] <= AsOfDate )   -- "₹"#,0

Sales MTD =
VAR AsOfDate = CALCULATE ( MAX ( Sales[OrderDate] ), REMOVEFILTERS ( 'Date' ) )
VAR MonthStart = DATE ( YEAR ( AsOfDate ), MONTH ( AsOfDate ), 1 )
RETURN
    CALCULATE ( [Total Sales], 'Date'[Date] >= MonthStart, 'Date'[Date] <= AsOfDate )   -- "₹"#,0

Sales 3M Rolling =
CALCULATE (
    [Total Sales],
    DATESINPERIOD ( 'Date'[Date], MAX ( 'Date'[Date] ), -3, MONTH )
)                                                       -- "₹"#,0
```

## Customer and product analytics

```dax
Orders per Customer = DIVIDE ( [Orders], [Active Customers] )   -- 0.0

-- Note: a "repeat customer rate" was replaced by purchase frequency on purpose.
-- Every customer in this synthetic dataset orders more than once, so the rate
-- is structurally pinned at 100% and measures nothing. Frequency (17.0 orders
-- per customer here) is honest about the data and still reads as retention.

Product Rank =
RANKX ( ALLSELECTED ( Product[ProductName] ), [Total Sales], , DESC, Dense )   -- #,0

% of Total Sales =
DIVIDE ( [Total Sales], CALCULATE ( [Total Sales], ALLSELECTED ( ) ) )   -- 0.0%
```

## Notes

- `Sales[LineAmount]`, `Sales[LineCost]` and `Sales[GrossProfit]` are **calculated
  columns**, not measures — they are defined in `Sales.tmdl`.
- `LineCost` uses `RELATED` through the `Sales → Product` relationship.
- `DIVIDE` is used everywhere instead of `/` so blank/zero denominators return blank
  rather than errors.
- The custom `+0.0%;-0.0%;0.0%` format keeps the sign on growth so a negative MoM
  reads as `-4.2%`, not `4.2%`.
