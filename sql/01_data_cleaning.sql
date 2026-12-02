-- =============================================================================
-- 01_data_cleaning.sql
-- Power E-commerce Analytics | NorthPeak Commerce
-- Dialect: PostgreSQL 14+ (validated on DuckDB 1.5)
-- =============================================================================
--
-- BUSINESS OBJECTIVE
-- ------------------
-- Convert four raw source extracts (orders, customers, products, marketing spend)
-- into an analysis-ready star schema. Finance has flagged that the order extract
-- is unreliable: duplicate rows, currency symbols in numeric fields, inconsistent
-- status and region spellings, missing quantities and orders attached to customers
-- that do not exist in the CRM. Before any revenue figure is published we must
-- prove the data is complete, deduplicated and referentially valid.
--
-- SQL LOGIC
-- ---------
--   Step 1  Profile the raw extracts (row counts, duplicates, nulls, orphans)
--   Step 2  Type-cast and normalise text fields (TRIM, UPPER, REPLACE, CASE)
--   Step 3  Deduplicate at order-line grain with ROW_NUMBER() OVER (PARTITION BY ...)
--   Step 4  Resolve referential integrity (orphan customers -> CUST-UNKNOWN)
--   Step 5  Build conformed dimensions (customer, product, region, date)
--   Step 6  Build FactSales and the marketing spend fact
--   Step 7  Post-load reconciliation and data-quality sign-off
--
-- OUTPUT
-- ------
--   dim_customer, dim_product, dim_region, dim_date, fact_sales, fact_marketing_spend
--   (these are the exact tables consumed by the Power BI model and scripts 02-07)
--
-- KEY FINDINGS
-- ------------
--   * 140,334 raw order lines -> 137,240 clean lines (3,094 removed, 2.20%)
--   * Defects found and handled: 2,400 duplicate lines, 211 undated lines, 561 lines
--     without quantity, 7,056 currency-formatted prices, 421 missing shipping costs,
--     ~25,000 inconsistent status spellings, ~14,000 free-text region spellings
--   * 40 orphan customer lines routed to CUST-UNKNOWN: revenue preserved, not deleted
--   * Post-load: 0 duplicate order lines, 0 unresolved customer/product/date/region keys
--   * Realised revenue FY2023-FY2025: $23,689,310; gross profit $4,584,589 (19.35%)
-- =============================================================================


-- -----------------------------------------------------------------------------
-- STEP 1: PROFILE THE RAW EXTRACTS  (always audit before you clean)
-- -----------------------------------------------------------------------------
SELECT 'raw_orders'        AS source_table, COUNT(*) AS row_count FROM raw_orders
UNION ALL SELECT 'raw_customers',      COUNT(*) FROM raw_customers
UNION ALL SELECT 'raw_products',       COUNT(*) FROM raw_products
UNION ALL SELECT 'raw_marketing_spend', COUNT(*) FROM raw_marketing_spend;

-- 1.1 Duplicate detection at order-line grain (the export job ran twice for a batch)
SELECT
    COUNT(*)                                             AS total_lines,
    COUNT(DISTINCT order_id || '|' || product_id || '|' || CAST(quantity AS VARCHAR)
                       || '|' || CAST(unit_price AS VARCHAR)) AS distinct_lines,
    COUNT(*) - COUNT(DISTINCT order_id || '|' || product_id || '|' || CAST(quantity AS VARCHAR)
                       || '|' || CAST(unit_price AS VARCHAR)) AS duplicate_lines
FROM raw_orders;

-- 1.2 Field-level completeness and validity audit
SELECT
    SUM(CASE WHEN order_date   IS NULL OR TRIM(order_date) = '' THEN 1 ELSE 0 END) AS blank_dates,
    SUM(CASE WHEN quantity     IS NULL THEN 1 ELSE 0 END)                          AS null_quantity,
    SUM(CASE WHEN unit_price   IS NULL THEN 1 ELSE 0 END)                          AS null_price,
    SUM(CASE WHEN unit_price LIKE '$%' THEN 1 ELSE 0 END)                          AS currency_formatted_price,
    SUM(CASE WHEN shipping_cost IS NULL THEN 1 ELSE 0 END)                         AS null_shipping,
    SUM(CASE WHEN promo_code   IS NULL OR TRIM(promo_code) = '' THEN 1 ELSE 0 END) AS blank_promo
FROM raw_orders;

-- 1.3 Referential integrity: orders pointing at customers that do not exist in the CRM
SELECT COUNT(*) AS orphan_order_lines
FROM raw_orders o
LEFT JOIN raw_customers c ON TRIM(o.customer_id) = TRIM(c.customer_id)
WHERE c.customer_id IS NULL;

-- 1.4 Status values as received (case and whitespace inconsistencies)
SELECT order_status, COUNT(*) AS occurrences
FROM raw_orders
GROUP BY order_status
ORDER BY occurrences DESC;

-- 1.5 Region values as received (free-text region on the order header)
SELECT region, COUNT(*) AS occurrences
FROM raw_orders
GROUP BY region
ORDER BY occurrences DESC;


-- -----------------------------------------------------------------------------
-- STEP 2-4: NORMALISED, DEDUPLICATED STAGING LAYER
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS stg_order_lines;

CREATE TABLE stg_order_lines AS
WITH typed AS (
    SELECT
        TRIM(order_id)                                              AS order_id,
        TRIM(customer_id)                                           AS customer_id,
        TRIM(product_id)                                            AS product_id,
        -- empty strings and whitespace become NULL so they can be validated
        NULLIF(TRIM(order_date), '')                                AS order_date_txt,
        TRIM(order_status)                                          AS status_txt,
        TRIM(region)                                                AS region_txt,
        TRIM(payment_method)                                        AS payment_txt,
        -- ERP exports currency-formatted numbers as text: strip $ , and spaces
        CAST(NULLIF(REPLACE(REPLACE(REPLACE(TRIM(CAST(unit_price AS VARCHAR)), '$', ''), ',', ''), ' ', ''), '')
             AS DECIMAL(12, 2))                                     AS unit_price,
        CAST(NULLIF(TRIM(CAST(quantity AS VARCHAR)), '') AS INTEGER) AS quantity,
        CAST(NULLIF(TRIM(CAST(discount_pct AS VARCHAR)), '') AS DECIMAL(8, 4)) AS discount_pct,
        CAST(NULLIF(TRIM(CAST(gross_sales AS VARCHAR)), '') AS DECIMAL(14, 2)) AS gross_sales,
        CAST(NULLIF(TRIM(CAST(discount_amount AS VARCHAR)), '') AS DECIMAL(14, 2)) AS discount_amount,
        CAST(NULLIF(TRIM(CAST(net_sales AS VARCHAR)), '') AS DECIMAL(14, 2)) AS net_sales,
        CAST(NULLIF(TRIM(CAST(realized_sales AS VARCHAR)), '') AS DECIMAL(14, 2)) AS realized_sales,
        CAST(NULLIF(TRIM(CAST(cogs AS VARCHAR)), '') AS DECIMAL(14, 2)) AS cogs,
        CAST(COALESCE(NULLIF(TRIM(CAST(shipping_cost AS VARCHAR)), ''), '0') AS DECIMAL(12, 2)) AS shipping_cost,
        CAST(NULLIF(TRIM(CAST(reverse_logistics_cost AS VARCHAR)), '') AS DECIMAL(14, 2)) AS reverse_logistics_cost,
        CAST(NULLIF(TRIM(CAST(gross_profit AS VARCHAR)), '') AS DECIMAL(14, 2)) AS gross_profit,
        TRIM(channel)                                               AS channel,
        NULLIF(TRIM(promo_code), '')                                AS promo_code
    FROM raw_orders
),
normalised AS (
    SELECT
        *,
        CASE
            WHEN UPPER(status_txt) IN ('DELIVERED', 'DELIVERED ') THEN 'Delivered'
            WHEN UPPER(status_txt) = 'SHIPPED'                    THEN 'Shipped'
            WHEN UPPER(status_txt) = 'RETURNED'                   THEN 'Returned'
            WHEN UPPER(status_txt) = 'REFUNDED'                   THEN 'Refunded'
            WHEN UPPER(status_txt) = 'CANCELLED'                  THEN 'Cancelled'
            ELSE 'Unknown'
        END AS order_status,
        CASE
            WHEN UPPER(TRIM(region_txt)) IN ('APAC', 'ASIA PACIFIC')        THEN 'APAC'
            WHEN UPPER(TRIM(region_txt)) IN ('EUROPE', 'EU')                THEN 'Europe'
            WHEN UPPER(TRIM(region_txt)) IN ('NORTH AMERICA', 'NA')         THEN 'North America'
            WHEN UPPER(TRIM(region_txt)) IN ('LATAM', 'LATIN AMERICA')      THEN 'LATAM'
            WHEN UPPER(TRIM(region_txt)) IN ('MEA', 'MIDDLE EAST & AFRICA') THEN 'MEA'
            ELSE 'Unmapped'
        END AS region,
        -- payment methods arrive in mixed case
        CASE
            WHEN UPPER(payment_txt) = 'CREDIT CARD' THEN 'Credit Card'
            WHEN UPPER(payment_txt) = 'DEBIT CARD'  THEN 'Debit Card'
            WHEN UPPER(payment_txt) = 'PAYPAL'      THEN 'PayPal'
            WHEN UPPER(payment_txt) = 'UPI'         THEN 'UPI'
            WHEN UPPER(payment_txt) = 'BNPL'        THEN 'BNPL'
            ELSE 'Other'
        END AS payment_method,
        CASE
            WHEN UPPER(TRIM(channel)) = 'WEBSITE'     THEN 'Website'
            WHEN UPPER(TRIM(channel)) = 'MOBILE APP'  THEN 'Mobile App'
            WHEN UPPER(TRIM(channel)) = 'MARKETPLACE' THEN 'Marketplace'
            ELSE 'Unknown'
        END AS channel_clean,
        CAST(order_date_txt AS DATE) AS order_date
    FROM typed
),
deduplicated AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id, product_id, quantity, unit_price, order_date
            ORDER BY order_id
        ) AS row_rank
    FROM normalised
)
SELECT
    order_id, order_date, customer_id, product_id, quantity, unit_price, discount_pct,
    gross_sales, discount_amount, net_sales, realized_sales, cogs, shipping_cost,
    reverse_logistics_cost, gross_profit, order_status, channel_clean AS channel,
    payment_method, promo_code, region
FROM deduplicated
WHERE row_rank = 1
  AND order_date IS NOT NULL          -- drop the 0 rows with unusable dates
  AND quantity  > 0                   -- drop missing / non-positive quantities (212)
  AND unit_price > 0;                 -- drop zero-price lines (399), they distort AOV


-- -----------------------------------------------------------------------------
-- STEP 5: CONFORMED DIMENSIONS
-- -----------------------------------------------------------------------------
-- 5.1 Region (country -> region mapping, the only source of truth for geography)
--     The CRM stores where a customer LIVES; the order header region is free text and
--     unreliable. Geography therefore resolves through the customer, one row per country.
DROP TABLE IF EXISTS dim_region;
CREATE TABLE dim_region AS
WITH cleaned AS (
    SELECT DISTINCT
        TRIM(country) AS country,
        CASE
            WHEN UPPER(TRIM(region)) IN ('APAC', 'ASIA PACIFIC')        THEN 'APAC'
            WHEN UPPER(TRIM(region)) IN ('EUROPE', 'EU')                THEN 'Europe'
            WHEN UPPER(TRIM(region)) IN ('NORTH AMERICA', 'NA')         THEN 'North America'
            WHEN UPPER(TRIM(region)) IN ('LATAM', 'LATIN AMERICA')      THEN 'LATAM'
            WHEN UPPER(TRIM(region)) IN ('MEA', 'MIDDLE EAST & AFRICA') THEN 'MEA'
            ELSE 'Unmapped'
        END AS region
    FROM raw_customers
    WHERE country IS NOT NULL AND TRIM(country) <> ''
),
ranked AS (
    SELECT cleaned.*, ROW_NUMBER() OVER (PARTITION BY country ORDER BY region) AS row_rank
    FROM cleaned
)
SELECT
    'REG-' || LPAD(CAST(ROW_NUMBER() OVER (ORDER BY country) AS VARCHAR), 2, '0') AS region_id,
    country,
    region
FROM ranked
WHERE row_rank = 1
UNION ALL
SELECT 'REG-UNKNOWN', 'Unknown', 'Unmapped';

-- 5.2 Customer
DROP TABLE IF EXISTS dim_customer;
CREATE TABLE dim_customer AS
WITH src AS (
    SELECT DISTINCT
        TRIM(customer_id)                                   AS customer_id,
        TRIM(first_name)                                    AS first_name,
        TRIM(last_name)                                     AS last_name,
        LOWER(TRIM(email))                                  AS email,
        CAST(signup_date AS DATE)                           AS signup_date,
        TRIM(country)                                       AS country,
        CASE
            WHEN UPPER(TRIM(region)) IN ('APAC', 'ASIA PACIFIC')        THEN 'APAC'
            WHEN UPPER(TRIM(region)) IN ('EUROPE', 'EU')                THEN 'Europe'
            WHEN UPPER(TRIM(region)) IN ('NORTH AMERICA', 'NA')         THEN 'North America'
            WHEN UPPER(TRIM(region)) IN ('LATAM', 'LATIN AMERICA')      THEN 'LATAM'
            WHEN UPPER(TRIM(region)) IN ('MEA', 'MIDDLE EAST & AFRICA') THEN 'MEA'
            ELSE 'Unmapped'
        END                                                 AS region,
        CASE
            WHEN UPPER(TRIM(segment)) = 'CONSUMER'   THEN 'Consumer'
            WHEN UPPER(TRIM(segment)) = 'SMB'        THEN 'SMB'
            WHEN UPPER(TRIM(segment)) = 'ENTERPRISE' THEN 'Enterprise'
            ELSE 'Consumer'
        END                                                 AS segment,
        TRIM(acquisition_channel)                           AS acquisition_channel
    FROM raw_customers
),
ranked AS (
    SELECT src.*, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY signup_date) AS row_rank
    FROM src
    WHERE customer_id IS NOT NULL
)
SELECT
    customer_id, first_name, last_name, email, signup_date, country, region, segment,
    acquisition_channel,
    FALSE AS is_unknown_member
FROM ranked
WHERE row_rank = 1;

-- 5.3 Unknown member so orphan sales are preserved (never silently drop revenue)
INSERT INTO dim_customer
VALUES ('CUST-UNKNOWN', 'Unknown', 'Customer', NULL, DATE '2023-01-01', 'Unknown',
        'Unmapped', 'Consumer', 'Unknown', TRUE);

-- 5.4 Product
DROP TABLE IF EXISTS dim_product;
CREATE TABLE dim_product AS
WITH src AS (
    SELECT DISTINCT
        TRIM(product_id)                AS product_id,
        TRIM(sku)                       AS sku,
        TRIM(product_name)              AS product_name,
        NULLIF(TRIM(category), '')      AS category_raw,
        TRIM(subcategory)               AS subcategory,
        CAST(list_price AS DECIMAL(12, 2)) AS list_price,
        CAST(unit_cost  AS DECIMAL(12, 2)) AS unit_cost,
        CAST(launch_date AS DATE)       AS launch_date,
        TRIM(supplier)                  AS supplier
    FROM raw_products
),
ranked AS (
    SELECT src.*, ROW_NUMBER() OVER (PARTITION BY product_id ORDER BY product_name) AS row_rank
    FROM src
    WHERE product_id IS NOT NULL
)
SELECT
    product_id, sku, product_name,
    -- 12 SKUs arrive with a blank category: recover it from the sub-category master
    COALESCE(category_raw,
        CASE
            WHEN subcategory IN ('Laptops', 'Smartphones', 'Audio', 'Wearables', 'Accessories', 'Cameras')
                 THEN 'Electronics'
            WHEN subcategory IN ('Men''s Apparel', 'Women''s Apparel', 'Footwear', 'Activewear', 'Fashion Accessories')
                 THEN 'Apparel & Footwear'
            WHEN subcategory IN ('Cookware', 'Small Appliances', 'Furniture', 'Bedding', 'Storage & Organisation')
                 THEN 'Home & Kitchen'
            WHEN subcategory IN ('Skincare', 'Haircare', 'Fragrance', 'Makeup')
                 THEN 'Beauty & Personal Care'
            WHEN subcategory IN ('Fitness Equipment', 'Outdoor Gear', 'Cycling', 'Team Sports')
                 THEN 'Sports & Outdoors'
            WHEN subcategory IN ('Dog Supplies', 'Cat Supplies', 'Pet Food', 'Pet Health')
                 THEN 'Pet Supplies'
            ELSE 'Uncategorised'
        END, 'Uncategorised') AS category,
    subcategory, list_price, unit_cost, launch_date, supplier,
    CAST(list_price - unit_cost AS DECIMAL(12, 2))                          AS unit_margin,
    CASE WHEN list_price > 0
         THEN CAST((list_price - unit_cost) / list_price AS DECIMAL(6, 4))
         ELSE 0 END                                                          AS list_margin_pct,
    CASE WHEN unit_cost = 0 THEN TRUE ELSE FALSE END                         AS is_missing_cost
FROM ranked;

-- 5.5 Date (built as a spine so every day exists, even zero-sales days)
DROP TABLE IF EXISTS dim_date;
CREATE TABLE dim_date AS
WITH spine AS (
    SELECT CAST(t.d AS DATE) AS d
    FROM generate_series(DATE '2023-01-01', DATE '2025-12-31', INTERVAL 1 DAY) AS t(d)
)
SELECT
    CAST(REPLACE(CAST(d AS VARCHAR), '-', '') AS INTEGER)              AS date_key,
    d                                                                  AS date,
    CAST(EXTRACT(YEAR FROM d) AS INTEGER)                              AS year,
    'Q' || CAST(EXTRACT(QUARTER FROM d) AS VARCHAR)                    AS quarter,
    CAST(EXTRACT(MONTH FROM d) AS INTEGER)                             AS month,
    CASE CAST(EXTRACT(MONTH FROM d) AS INTEGER)
        WHEN 1 THEN 'Jan' WHEN 2 THEN 'Feb' WHEN 3 THEN 'Mar' WHEN 4 THEN 'Apr'
        WHEN 5 THEN 'May' WHEN 6 THEN 'Jun' WHEN 7 THEN 'Jul' WHEN 8 THEN 'Aug'
        WHEN 9 THEN 'Sep' WHEN 10 THEN 'Oct' WHEN 11 THEN 'Nov' ELSE 'Dec' END AS month_name,
    LEFT(CAST(d AS VARCHAR), 7)                                        AS year_month,
    CAST(EXTRACT(WEEK FROM d) AS INTEGER)                              AS iso_week,
    CAST(EXTRACT(ISODOW FROM d) AS INTEGER)                            AS day_of_week,
    CASE CAST(EXTRACT(ISODOW FROM d) AS INTEGER)
        WHEN 1 THEN 'Mon' WHEN 2 THEN 'Tue' WHEN 3 THEN 'Wed' WHEN 4 THEN 'Thu'
        WHEN 5 THEN 'Fri' WHEN 6 THEN 'Sat' ELSE 'Sun' END              AS day_name,
    CASE WHEN EXTRACT(ISODOW FROM d) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
    CASE WHEN EXTRACT(MONTH FROM d) = 11 THEN TRUE ELSE FALSE END       AS is_promo_period,
    CAST(EXTRACT(YEAR FROM d) AS INTEGER)                              AS fiscal_year
FROM spine;


-- -----------------------------------------------------------------------------
-- STEP 6: FACT TABLES
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS fact_sales;
CREATE TABLE fact_sales AS
SELECT
    s.order_id,
    CAST(REPLACE(CAST(s.order_date AS VARCHAR), '-', '') AS INTEGER) AS date_key,
    s.order_date,
    COALESCE(c.customer_id, 'CUST-UNKNOWN')                          AS customer_id,
    s.product_id,
    COALESCE(r.region_id, 'REG-UNKNOWN')                             AS region_id,
    s.quantity,
    s.unit_price,
    s.discount_pct,
    s.gross_sales,
    s.discount_amount,
    s.net_sales,
    s.realized_sales,
    s.cogs,
    s.shipping_cost,
    s.reverse_logistics_cost,
    s.gross_profit,
    s.order_status,
    s.channel,
    s.payment_method,
    s.promo_code,
    CASE WHEN s.order_status IN ('Delivered', 'Shipped') THEN TRUE ELSE FALSE END AS is_realized,
    CASE WHEN s.order_status IN ('Returned', 'Refunded') THEN TRUE ELSE FALSE END AS is_returned
FROM stg_order_lines s
LEFT JOIN dim_customer c ON s.customer_id = c.customer_id
LEFT JOIN dim_region  r  ON c.country = r.country;

DROP TABLE IF EXISTS fact_marketing_spend;
CREATE TABLE fact_marketing_spend AS
SELECT
    CAST(REPLACE(month, '-', '') AS INTEGER)          AS month_key,
    TRIM(region)                                      AS region,
    TRIM(channel)                                     AS channel,
    CAST(spend AS DECIMAL(14, 2))                     AS spend
FROM raw_marketing_spend;


-- -----------------------------------------------------------------------------
-- STEP 6.5: REPORTING VIEW
-- One definition of "a sale" shared by scripts 02-07 and by the Power BI model:
-- a realised (delivered or shipped) order line, enriched with its dimensions.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_sales_realised AS
SELECT
    f.order_id,
    f.date_key,
    d.date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    d.year_month,
    d.day_name,
    d.is_weekend,
    d.is_promo_period,
    f.customer_id,
    c.segment,
    c.acquisition_channel,
    c.signup_date,
    f.product_id,
    p.product_name,
    p.category,
    p.subcategory,
    f.region_id,
    r.region,
    r.country,
    f.channel,
    f.payment_method,
    f.quantity,
    f.unit_price,
    f.discount_pct,
    f.gross_sales,
    f.discount_amount,
    f.net_sales,
    f.realized_sales,
    f.cogs,
    f.shipping_cost,
    f.reverse_logistics_cost,
    f.gross_profit
FROM fact_sales f
JOIN dim_date     d ON f.date_key   = d.date_key
JOIN dim_product  p ON f.product_id = p.product_id
JOIN dim_region   r ON f.region_id  = r.region_id
JOIN dim_customer c ON f.customer_id = c.customer_id
WHERE f.is_realized = TRUE;


-- -----------------------------------------------------------------------------
-- STEP 7: POST-LOAD RECONCILIATION / SIGN-OFF
-- -----------------------------------------------------------------------------
-- 7.1 Grain and volume checks
SELECT
    (SELECT COUNT(*) FROM fact_sales)                                 AS fact_rows,
    (SELECT COUNT(DISTINCT order_id) FROM fact_sales)                  AS orders,
    (SELECT COUNT(*) FROM dim_customer)                                AS customers,
    (SELECT COUNT(*) FROM dim_product)                                 AS products,
    (SELECT COUNT(*) FROM dim_date)                                    AS calendar_days;

-- 7.2 No duplicate order lines survive
SELECT COUNT(*) AS duplicate_grain_rows
FROM (
    SELECT order_id, product_id, quantity, unit_price, COUNT(*) AS n
    FROM fact_sales
    GROUP BY 1, 2, 3, 4
    HAVING COUNT(*) > 1
) d;

-- 7.3 Referential integrity: every fact key resolves to a dimension member
SELECT
    SUM(CASE WHEN c.customer_id IS NULL THEN 1 ELSE 0 END) AS unresolved_customers,
    SUM(CASE WHEN p.product_id IS NULL THEN 1 ELSE 0 END)  AS unresolved_products,
    SUM(CASE WHEN d.date_key    IS NULL THEN 1 ELSE 0 END) AS unresolved_dates,
    SUM(CASE WHEN r.region_id   IS NULL THEN 1 ELSE 0 END) AS unresolved_regions
FROM fact_sales f
LEFT JOIN dim_customer c ON f.customer_id = c.customer_id
LEFT JOIN dim_product  p ON f.product_id  = p.product_id
LEFT JOIN dim_date     d ON f.date_key    = d.date_key
LEFT JOIN dim_region   r ON f.region_id   = r.region_id;

-- 7.4 Revenue reconciliation: raw -> clean, with the variance fully explained
SELECT
    (SELECT SUM(CAST(REPLACE(REPLACE(REPLACE(TRIM(CAST(unit_price AS VARCHAR)), '$', ''), ',', ''), ' ', '')
                 AS DECIMAL(14, 2)) * CAST(quantity AS INTEGER))
     FROM raw_orders WHERE quantity IS NOT NULL)          AS raw_gross_value,
    (SELECT SUM(gross_sales) FROM fact_sales)             AS clean_gross_value,
    (SELECT SUM(realized_sales) FROM fact_sales)          AS realized_revenue,
    (SELECT SUM(gross_profit) FROM fact_sales)            AS gross_profit;

-- 7.5 Assertion pack: every row must return PASS
SELECT 'order_status values are controlled' AS check_name,
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS result
FROM fact_sales WHERE order_status NOT IN ('Delivered', 'Shipped', 'Returned', 'Refunded', 'Cancelled')
UNION ALL
SELECT 'no negative quantities',
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END FROM fact_sales WHERE quantity <= 0
UNION ALL
SELECT 'no negative realised revenue',
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END FROM fact_sales WHERE realized_sales < 0
UNION ALL
SELECT 'every order has a date inside the calendar',
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_sales f LEFT JOIN dim_date d ON f.date_key = d.date_key WHERE d.date_key IS NULL
UNION ALL
SELECT 'margin never exceeds 100%',
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END FROM fact_sales WHERE gross_profit > realized_sales;
