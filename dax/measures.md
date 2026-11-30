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

```dax
Sales LY = CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )   -- "₹"#,0

Sales YoY % = DIVIDE ( [Total Sales] - [Sales LY], [Sales LY] )   -- +0.0%;-0.0%;0.0%

Sales MoM % =
VAR CurrentMonth  = [Total Sales]
VAR PreviousMonth = CALCULATE ( [Total Sales], DATEADD ( 'Date'[Date], -1, MONTH ) )
RETURN DIVIDE ( CurrentMonth - PreviousMonth, PreviousMonth )     -- +0.0%;-0.0%;0.0%

Sales YTD = TOTALYTD ( [Total Sales], 'Date'[Date] )    -- "₹"#,0
Sales QTD = TOTALQTD ( [Total Sales], 'Date'[Date] )    -- "₹"#,0
Sales MTD = TOTALMTD ( [Total Sales], 'Date'[Date] )    -- "₹"#,0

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
