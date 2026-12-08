# Data Dictionary

**Model:** `EcommerceAnalytics` · **Grain:** one row per order line in `fact_sales`
**Period:** 2023-01-01 to 2025-12-28 · **Currency:** USD · **Snapshot date:** 2025-12-28

---

## 1. Model at a glance

| Table | Type | Grain | Rows | Primary key |
|---|---|---|---:|---|
| `fact_sales` | Fact | One order line | 137,240 | `order_id` + `product_id` + `quantity` + `unit_price` |
| `fact_marketing_spend` | Fact | Month × region × channel | 540 | `month_key` + `region` + `channel` |
| `dim_customer` | Dimension | One customer | 40,001 | `customer_id` |
| `dim_product` | Dimension | One SKU | 405 | `product_id` |
| `dim_date` | Dimension | One calendar day | 1,096 | `date_key` (YYYYMMDD) |
| `dim_region` | Dimension | One country | 15 | `region_id` (14 countries plus `REG-UNKNOWN`) |

**Relationships:** `fact_sales[date_key] → dim_date[date_key]`, `customer_id → dim_customer`,
`product_id → dim_product`, `region_id → dim_region`. All single-direction, one-to-many.

---

## 2. `fact_sales`

| Field | Type | Description | Business rule |
|---|---|---|---|
| `order_id` | text | Order identifier, shared by all lines of one basket | Never null |
| `date_key` | integer | `YYYYMMDD` key to `dim_date` | Must resolve to a calendar day |
| `order_date` | date | Date the order was placed | Within 2023-01-01 … 2025-12-28 |
| `customer_id` | text | Buying customer | `CUST-UNKNOWN` if not in CRM |
| `product_id` | text | SKU purchased | Must exist in `dim_product` |
| `region_id` | text | Customer region key | Must exist in `dim_region` |
| `quantity` | integer | Units on the line | `> 0` after cleaning |
| `unit_price` | decimal(12,2) | Price per unit before discount | `> 0`; currency symbols stripped at load |
| `discount_pct` | decimal(8,4) | Discount rate applied (0.18 = 18%) | 0 – 0.55 |
| `gross_sales` | decimal(14,2) | `quantity × unit_price` | Before discount |
| `discount_amount` | decimal(14,2) | `gross_sales × discount_pct` | ≥ 0 |
| `net_sales` | decimal(14,2) | `gross_sales − discount_amount` | Before returns |
| `realized_sales` | decimal(14,2) | Net sales **only** for delivered/shipped lines, else 0 | The revenue measure |
| `cogs` | decimal(14,2) | `quantity × unit_cost` for realised lines | 0 for returned/cancelled |
| `shipping_cost` | decimal(12,2) | Allocated outbound shipping for the line | 0 when missing |
| `reverse_logistics_cost` | decimal(14,2) | Return shipping cost on returned lines | 0 if not returned |
| `gross_profit` | decimal(14,2) | `realized_sales − cogs − shipping_cost − reverse_logistics_cost` | Can be negative |
| `order_status` | text | Delivered, Shipped, Returned, Refunded, Cancelled | Controlled list |
| `is_realized` | boolean | `order_status IN ('Delivered','Shipped')` | Drives revenue |
| `is_returned` | boolean | `order_status IN ('Returned','Refunded')` | Drives return analysis |
| `channel` | text | Website, Mobile App, Marketplace | Controlled list |
| `payment_method` | text | Credit Card, Debit Card, PayPal, UPI, BNPL, Other | Normalised from mixed case |
| `promo_code` | text | Promotional code, null if none | Free text |

---

## 3. `dim_customer`

| Field | Type | Description |
|---|---|---|
| `customer_id` | text | Surrogate business key (`CUST-000001`) |
| `first_name`, `last_name` | text | Customer name (synthetic) |
| `email` | text | Lower-cased email; null where the CRM had none |
| `signup_date` | date | Account creation date (may precede the analysis window) |
| `country` | text | Country of record (15 values) |
| `region` | text | North America, Europe, APAC, LATAM, MEA, Unmapped |
| `segment` | text | Consumer, SMB, Enterprise |
| `acquisition_channel` | text | Paid Search, Organic Search, Social, Affiliate, Email, Marketplace, Unknown |
| `is_unknown_member` | boolean | True only for `CUST-UNKNOWN` (40 orphan order lines) |

**Note:** `CUST-UNKNOWN` preserves revenue from orders whose customer was missing in the CRM. It is
excluded from customer-behaviour analysis but included in revenue totals.

---

## 4. `dim_product`

| Field | Type | Description |
|---|---|---|
| `product_id` | text | SKU key (`PROD-00001`) |
| `sku` | text | Alternate SKU code |
| `product_name` | text | Display name |
| `category` | text | 6 categories; 12 blank categories recovered from sub-category |
| `subcategory` | text | 24 sub-categories |
| `list_price` | decimal(12,2) | Catalogue price |
| `unit_cost` | decimal(12,2) | Landed cost per unit; 18 records arrived as 0 and are flagged |
| `launch_date` | date | First availability |
| `supplier` | text | Supplier reference (`SUP-001` … `SUP-025`) |
| `unit_margin` | decimal(12,2) | `list_price − unit_cost` |
| `list_margin_pct` | decimal(6,4) | `(list_price − unit_cost) / list_price` |
| `is_missing_cost` | boolean | True where `unit_cost = 0` (cost data missing, not free) |

---

## 5. `dim_date`

| Field | Type | Description |
|---|---|---|
| `date_key` | integer | `YYYYMMDD`, joins to `fact_sales` |
| `date` | date | Calendar date |
| `year` | integer | Fiscal year (2023–2025) |
| `quarter` | text | `Q1`–`Q4` |
| `month` | integer | 1–12 |
| `month_name` | text | `Jan`–`Dec` |
| `year_month` | text | `YYYY-MM` |
| `iso_week` | integer | ISO week number |
| `day_of_week` | integer | ISO 1 = Monday … 7 = Sunday |
| `day_name` | text | `Mon`–`Sun` |
| `is_weekend` | boolean | Saturday or Sunday |
| `is_promo_period` | boolean | November or 26–27 December |
| `fiscal_year` | integer | Alias of `year` for fiscal reporting |

A full date spine is generated so that days with zero sales still appear in trend visuals and time
intelligence functions behave correctly.

---

## 6. `dim_region` and `fact_marketing_spend`

**`dim_region`**: `region_id`, `country`, `region`. One row per country plus `REG-UNKNOWN`.

**`fact_marketing_spend`**: `month_key` (`YYYYMM`), `region`, `channel`, `spend` (decimal). Used for
ROAS and blended CAC. Spend is attributed to the month incurred, not to a cohort.

---

## 7. Metric definitions (governed)

| Metric | Formula | Notes |
|---|---|---|
| Gross Sales | `SUM(gross_sales)` | Before discount, before returns |
| Discount Rate | `SUM(discount_amount) / SUM(gross_sales)` | 18.0% across three years |
| Net Sales | `SUM(net_sales)` | After discount, before returns |
| Realised Revenue | `SUM(realized_sales)` | Delivered or shipped lines only; **the revenue KPI** |
| Gross Profit | `SUM(gross_profit)` | After COGS, shipping and reverse logistics |
| Gross Margin % | `Gross Profit / Realised Revenue` | 19.35% across three years |
| AOV | `Realised Revenue / COUNT(DISTINCT order_id)` | $289.88 in FY2025 |
| Active Customer | Customer with ≥ 1 realised order in the period | Period-scoped |
| Repeat Purchase Rate | Customers with ≥ 2 lifetime orders / all buyers | 50.5% |
| 12-Month Retention | Buyers active in year N−1 who buy in year N / buyers active in N−1 | 38.0% |
| Customer Lifetime Value | `SUM(gross_profit over 24 months) / COUNT(DISTINCT customer_id)` | $112 per buyer |
| Revenue per Customer | `SUM(realized_sales) / COUNT(DISTINCT customer_id)` | $610 across three years; $477 in FY2025 |
| Return Rate | Returned lines / all lines | 7.2% overall; Apparel 12.6% |
| ROAS | Revenue / Marketing Spend | Marketplace 6.13x in FY2025 |
| Blended CAC | Marketing Spend / New Customers | Region × year |
| RFM R score | `6 − NTILE(5) OVER (ORDER BY recency_days ASC)` | Recent buyer = 5 |
| RFM F / M score | `NTILE(5) OVER (ORDER BY frequency / monetary ASC)` | Highest = 5 |

---

## 8. Data-quality rules and outcomes

| Rule | Test | Result |
|---|---|---|
| Unique order lines | `ROW_NUMBER() OVER (PARTITION BY order_id, product_id, quantity, unit_price, order_date)` | 2,400 duplicate lines identified and removed |
| Valid dates | `order_date IS NOT NULL` after trimming | 211 undated lines rejected |
| Valid quantity | `quantity > 0` | 561 lines rejected |
| Valid price | `unit_price > 0` | Zero-priced lines rejected |
| Controlled status | 5 allowed values | ~25,000 variants normalised |
| Controlled region | 5 regions + Unmapped | ~14,000 variants normalised |
| Referential integrity | Fact keys resolve to dimensions | 0 unresolved after adding unknown members |
| Margin sanity | `gross_profit <= realized_sales` | Pass |

**Reconciliation:** 140,334 raw lines → 137,240 clean lines (**3,094 removed, 2.20%**), fully accounted
for by duplicates, undated lines, missing quantities and zero-price lines. Revenue on the clean model is
**$23,689,310** realised across three years.

---

## 9. Known limitations

1. `unit_cost` is the catalogue cost; it does not vary by supplier, season or volume.
2. Marketing spend exists at month × region × channel only, so CAC cannot be computed for individual
   acquisition channels.
3. Shipping cost is allocated per order and split evenly across lines in that order.
4. `CUST-UNKNOWN` holds 40 orphan order lines and is excluded from behavioural analysis.
5. Three years of history limits statistical seasonality testing; the dashboard shows observed indices.
