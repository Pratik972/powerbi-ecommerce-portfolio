# Data dictionary

All money columns are INR (₹). Dates are ISO (`yyyy-mm-dd`) in the CSVs and typed as
`date` on load.

## Customer (dimension, 600 rows, `data/customers.csv`)

| Column | Type | Notes |
|---|---|---|
| CustomerID | int64 | primary key, 1–600 |
| CustomerName | text | synthetic `First Last` |
| Segment | text | Consumer 68% / Corporate 22% / Home Office 10% |
| Country | text | US 38%, India 22%, UK 16%, Germany 14%, Australia 10% |
| State | text | depends on country |
| City | text | depends on state |
| SignupDate | date | 2023-10-08 → 2025-01-01, always on/before first order |

## Product (dimension, 60 rows, `data/products.csv`)

| Column | Type | Notes |
|---|---|---|
| ProductID | int64 | primary key, 1001+ |
| ProductName | text | `{SubCategory} {CAT}-NN` |
| Category | text | Electronics, Home & Kitchen, Sports, Office |
| SubCategory | text | 3 per category |
| UnitCost | decimal | 5–400 |
| ListPrice | decimal | 12–899, always > UnitCost |

## Date (dimension, 669 rows, `data/dates.csv`) — marked as date table

| Column | Type | Notes |
|---|---|---|
| Date | date | 2025-01-01 → 2026-10-31, exactly the fact period (no stub dates, so a slicer never lands on an empty page) |
| Year | int | 2025–2026 |
| Quarter | int | 1–4 |
| QuarterName | text | `Q1 2025` |
| Month | int | 1–12 |
| MonthName | text | `Jan` |
| MonthYear | text | `Jan 2025`, sorts by `MonthYearSort` |
| MonthYearSort | int | `yyyyMM`, hidden in the model |
| DayName | text | `Mon` |
| IsWeekend | boolean | Saturday/Sunday |

## Sales (fact, ~17,000 rows, one per order line, `data/sales.csv`)

| Column | Type | Notes |
|---|---|---|
| SalesID | int64 | primary key |
| OrderID | text | `ORD-2025-00042`, 1–4 lines per order |
| OrderDate | date | 2025-01-01 → 2026-10-31 |
| CustomerID | int64 | FK → Customer, hidden |
| ProductID | int64 | FK → Product, hidden |
| Channel | text | Web 42% / Mobile App 28% / Marketplace 22% / Retail Partner 8% |
| Quantity | int64 | 1–5, weighted to 1 |
| UnitPrice | decimal | ListPrice ±4% |
| DiscountPct | double | 0–45%, mean rises with marketplace channel |
| LineAmount | decimal | **calculated**: `Quantity * UnitPrice * (1 - DiscountPct)` |
| LineCost | decimal | **calculated**: `Quantity * RELATED ( Product[UnitCost] )` |
| GrossProfit | decimal | **calculated**: `LineAmount - LineCost` |

Shaping built into the generator: ~0.55 extra orders per month of growth, 1.6× in
Nov/Dec and 1.15× in Jun/Jul, 0.72× on weekends, Pareto-distributed customer
propensity (a small number of heavy buyers), so RFM/cohort visuals are not flat.
