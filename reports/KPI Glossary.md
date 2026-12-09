# KPI Glossary

**NorthPeak Commerce metric definitions**
Version 1.0 · Owner: Head of Commercial Analytics · Applies to: Power BI, SQL reporting, finance pack

Before I wrote any SQL, "revenue" meant three different things in three places: gross, net of
discount, and net of returns. Every KPI below has one definition, one formula and one owner,
and if a number appears in the report or the written analysis, it comes from here.

---

## 1. Conventions

| Convention | Rule |
|---|---|
| Currency | USD, no currency conversion applied |
| Revenue basis | **Realised**: delivered or shipped lines only |
| Rate aggregation | Computed from summed totals, never averaged from row-level rates |
| Time basis | Order date, fiscal calendar (Jan–Dec) |
| Snapshot | 2025-12-28 (latest order date in the dataset) |
| Rounding | Displayed at 1–2 dp; calculations always use full precision |

---

## 2. Revenue KPIs

### Gross Sales
- **Definition:** Value of goods at catalogue price before discount and before returns.
- **Formula:** `SUM(FactSales[GrossSales])`
- **Grain:** Order line · **Owner:** Finance
- **Three-year value:** $32,462,665
- **Note:** Used only as the starting point of the profit bridge; never quoted as revenue.

### Discount Amount / Discount Rate
- **Definition:** Value and percentage of gross sales given away through promotion.
- **Formula:** `Discount Rate = SUM(discount_amount) / SUM(gross_sales)`
- **Three-year value:** $5,851,628 / **18.0%**
- **Note:** A discount rate above 25% is the flag for margin review.

### Net Sales
- **Definition:** Gross sales less discounts, before returns.
- **Formula:** `SUM(FactSales[NetSales])`
- **Three-year value:** $26,611,037

### Net Revenue (Realised Revenue), the primary revenue KPI
- **Definition:** Net sales on delivered or shipped lines. Returns and cancellations are excluded and
  analysed separately.
- **SQL:** `SUM(realized_sales)` where `is_realized = TRUE`
- **DAX:** `SUM(FactSales[RealizedSales])`
- **Three-year value:** **$23,689,310** · FY2025: **$9,573,165**
- **Why not net sales?** A returned order is not revenue. Including it overstates both revenue and margin.

### Average Order Value (AOV)
- **Definition:** Realised revenue per distinct order.
- **Formula:** `Net Revenue / DISTINCTCOUNT(OrderID)`
- **FY2025:** **$289.88** · Three-year: $272*
- **Note:** Flat for three years ($286 → $290), the core signal behind the AOV recommendations.

---

## 3. Volume KPIs

| KPI | Definition | Formula | FY2025 |
|---|---|---|---|
| Orders | Distinct orders with at least one realised line | `DISTINCTCOUNT(OrderID)` | 33,023 |
| Order Lines | Rows in the fact table | `COUNTROWS(FactSales)` | 137,240 (3 yrs) |
| Units | Items sold | `SUM(Quantity)` | 241,227 (3 yrs) |
| Lines per Order | Basket complexity | `Order Lines / Orders` | 1.58 (3 yrs) |

---

## 4. Profitability KPIs

### COGS
- **Definition:** Landed cost of goods actually sold.
- **Formula:** `SUM(cogs)` on realised lines
- **Three-year value:** $18,709,286 (79.0% of revenue)

### Gross Profit
- **Definition:** Realised revenue less COGS, outbound shipping and reverse logistics.
- **Formula:** `SUM(gross_profit)` = `realized_sales − cogs − shipping_cost − reverse_logistics_cost`
- **Three-year value:** **$4,584,589**

### Gross Margin %
- **Definition:** Gross profit as a percentage of realised revenue.
- **Formula:** `Gross Profit / Net Revenue`
- **FY2025:** **19.94%** · Three-year: 19.35%
- **Note:** The only margin definition used in this project. "Contribution margin" is not used.

### Fulfillment Cost %
- **Definition:** Shipping plus reverse logistics as a percentage of revenue.
- **Formula:** `(SUM(shipping_cost) + SUM(reverse_logistics_cost)) / Net Revenue`
- **Range:** 1.0% (North America) to 2.7% (LATAM)

### Loss-making Line Rate
- **Definition:** Share of order lines with negative gross profit after discount, COGS and shipping.
- **Formula:** `COUNTROWS(FILTER(FactSales, gross_profit < 0)) / COUNTROWS(FactSales)`
- **Value:** **17.6%** (24,126 lines), destroying $205,220

---

## 5. Customer KPIs

### Active Customers
- **Definition:** Customers with at least one realised order in the period.
- **Formula:** `CALCULATE(DISTINCTCOUNT(FactSales[CustomerID]), FactSales[IsRealized] = TRUE)`
- **FY2025:** **20,059** (excludes `CUST-UNKNOWN`)

### New Customers
- **Definition:** Customers whose first realised order falls in the period.
- **Formula:** count of `DimCustomer[FirstOrderDate]` within period

### Repeat Purchase Rate
- **Definition:** Share of buying customers with two or more lifetime orders.
- **Formula:** `customers with orders >= 2 / all buying customers`
- **Value:** **50.5%** (19,186 of 38,798 customers have exactly one order)

### 12-Month Customer Retention %
- **Definition:** Share of customers active in year N−1 who order again in year N.
- **Formula:** `COUNT(customers active in N−1 ∩ active in N) / COUNT(customers active in N−1)`
- **Value:** **38.0%** (6,561 of 17,266)
- **Excludes:** `CUST-UNKNOWN`

### Customer Lifetime Value (24-month)
- **Definition:** Gross profit earned per buying customer over the trailing 24 months.
- **Formula:** `SUM(gross_profit over 24 months) / DISTINCTCOUNT(customer_id with a realised order in that window)`
- **Value:** **$112** (three years of gross profit per buyer, for reference: $118)
- **Limitation:** A backward-looking measure of value actually delivered, not a projection of what a customer
  will spend. It is also gross profit, not revenue, so it is not comparable to Revenue per Customer.
- **Why it changed:** the earlier definition was realised revenue divided by distinct customers over all
  dates. That is Revenue per Customer restated, and the two cards printed the same $610.58 side by side on
  the Customer Analytics page. A measure of customer value has to measure profit over a stated horizon.

### Revenue per Customer
- **Definition:** Revenue in the period divided by active customers in the period.
- **FY2025:** **$477** (+1.9% YoY)
- **All three years:** **$610**, the number that used to be published as lifetime value.

### Top Customer Contribution %
- **Definition:** Share of revenue generated by the top 10% of customers by lifetime revenue.
- **Value:** **38.0%** (top 20% = 57.2%, top 1% = 7.2%)

### RFM Scores
- **Definition:** Quintile scores 1–5 for Recency (reversed), Frequency and Monetary value.
- **Formula (SQL):** `6 − NTILE(5) OVER (ORDER BY recency_days ASC)` for R;
  `NTILE(5) OVER (ORDER BY frequency ASC)` for F and M
- **Segments:** Champions, Loyal Customers, Potential Loyalist, New Customers, Promising,
  Need Attention, At Risk, Cannot Lose Them, Hibernating, Lost

---

## 6. Operational and marketing KPIs

### Return Rate
- **Definition:** Share of order lines returned or refunded.
- **Value:** **7.2%** overall · Apparel **12.6%**

### ROAS (Return on Ad Spend)
- **Definition:** Realised revenue divided by marketing spend for the same month, region and channel.
- **Value FY2025:** Website 12.18x · App 14.38x · Marketplace **6.13x**
- **Limitation:** Monthly attribution, not cohort payback.

### Blended CAC
- **Definition:** Marketing spend divided by new customers acquired in the same period and region.
- **Note:** Available at region level only, because spend is not recorded per acquisition channel.

---

## 7. KPI-to-question map

| Executive question | KPIs used | Where |
|---|---|---|
| Is growth real and accelerating? | Net Revenue, YoY %, Orders, AOV, Active Customers | Page 1, `07_executive_kpis.sql` |
| Which products create profit? | Gross Profit, Gross Margin %, category mix | Page 2/4, `02`/`05` |
| New vs returning? | New Customers, Returning Revenue Share, Retention % | Page 3, `03`/`06` |
| Where does margin leak? | Discount Rate, Return Rate, Fulfillment Cost %, Loss-making Lines | Page 4, `05` |
| Who is leaving? | RFM segments, Recency, At-risk revenue | Page 3, `04` |
| Which regions to invest in? | Regional Revenue, Growth %, Margin %, Shipping % | Page 5, `07` |

---

## 8. Metric ownership

| KPI group | Owner | Review cadence |
|---|---|---|
| Revenue and profit | CFO / Finance Business Partner | Monthly close |
| Customer KPIs | Head of Retention | Weekly |
| Channel and media | CMO | Weekly |
| Regional | Regional GMs | Monthly |
| Data quality | Analytics | Every load |
