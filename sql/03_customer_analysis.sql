-- =============================================================================
-- 03_customer_analysis.sql
-- Power E-commerce Analytics | NorthPeak Commerce
-- Dialect: PostgreSQL 14+ (validated on DuckDB 1.5)
-- =============================================================================
--
-- BUSINESS OBJECTIVE
-- ------------------
-- Marketing is asking for a 20% budget increase on the assumption that the
-- business is acquisition-led. Before funding that, we need to know whether
-- growth is coming from new customers or from the existing base, which
-- acquisition channels produce customers who come back, and how dependent
-- revenue is on a small group of buyers.
--
-- SQL LOGIC
-- ---------
--   A. First order per customer (ROW_NUMBER) -> new vs returning revenue by month
--   B. Acquisition channel scorecard: volume, first-order value, 90-day repeat
--      rate, lifetime value and customer lifespan
--   C. Repeat purchase rate, overall and by cohort year
--   D. Orders-per-customer distribution (the shape of the base)
--   E. Concentration: revenue share of the top 1% / 5% / 10% / 20% of customers
--   F. Top 25 customers by lifetime value, with segment, region and margin
--   G. AOV by segment and region
--   H. Purchase cadence: average days between consecutive orders
--   I. Dormancy: customers with no order in the last 180 days
--
-- OUTPUT
-- ------
--   9 result sets feeding the Power BI "Customer Analytics" page.
--
-- KEY FINDINGS
-- ------------
--   * 38,798 buying customers; 19,186 (49.5%) place exactly one order
--   * Repeat purchase rate 50.5%; average historical lifetime value $610
--   * Top 1% of customers = 7.2% of revenue, top 10% = 38.0%, top 20% = 57.2%
--   * 12-month retention 38.0% (6,561 of 17,266 FY2024 buyers returned in FY2025)
--   * Lifetime value varies only ~10% across acquisition channels ($964 Email to
--     $1,059 Social): acquisition mix is not the lever, lifecycle is
-- =============================================================================


-- A. NEW vs RETURNING REVENUE BY MONTH ----------------------------------------
WITH first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date
    FROM v_sales_realised
    GROUP BY customer_id
),
tagged AS (
    SELECT
        s.year_month,
        s.year,
        s.month,
        s.customer_id,
        s.order_id,
        s.realized_sales,
        CASE WHEN f.first_order_date >= DATE_TRUNC('month', s.date)::DATE
             THEN 'New' ELSE 'Returning' END AS customer_type
    FROM v_sales_realised s
    JOIN first_order f ON s.customer_id = f.customer_id
)
SELECT
    year_month,
    ROUND(CAST(SUM(CASE WHEN customer_type = 'New' THEN realized_sales END) AS DECIMAL(14, 0)), 0)       AS new_customer_revenue,
    ROUND(CAST(SUM(CASE WHEN customer_type = 'Returning' THEN realized_sales END) AS DECIMAL(14, 0)), 0) AS returning_customer_revenue,
    COUNT(DISTINCT CASE WHEN customer_type = 'New' THEN customer_id END)                                AS new_customers,
    COUNT(DISTINCT customer_id)                                                                         AS active_customers,
    ROUND(CAST(SUM(CASE WHEN customer_type = 'Returning' THEN realized_sales END)
              / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 1)), 1)                              AS returning_revenue_share_pct
FROM tagged
GROUP BY year_month
ORDER BY year_month;

-- B. ACQUISITION CHANNEL SCORECARD --------------------------------------------
WITH first_order AS (
    SELECT
        customer_id,
        MIN(date)             AS first_order_date,
        MIN(order_id)         AS first_order_id
    FROM v_sales_realised
    GROUP BY customer_id
),
first_order_value AS (
    SELECT s.customer_id, SUM(s.realized_sales) AS first_order_revenue
    FROM v_sales_realised s
    JOIN first_order f ON s.order_id = f.first_order_id
    GROUP BY s.customer_id
),
lifecycle AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id)                        AS lifetime_orders,
        SUM(realized_sales)                             AS lifetime_revenue,
        MAX(date)                                       AS last_order_date,
        MIN(date)                                       AS first_order_date,
        COUNT(DISTINCT year_month)                      AS active_months
    FROM v_sales_realised
    GROUP BY customer_id
),
repeat_90 AS (
    SELECT DISTINCT s.customer_id
    FROM v_sales_realised s
    JOIN first_order f ON s.customer_id = f.customer_id
    WHERE s.date > f.first_order_date AND s.date <= f.first_order_date + INTERVAL '90 days'
)
SELECT
    c.acquisition_channel,
    COUNT(DISTINCT c.customer_id)                                                             AS customers,
    ROUND(CAST(AVG(fov.first_order_revenue) AS DECIMAL(10, 2)), 2)                             AS avg_first_order_value,
    ROUND(CAST(COUNT(DISTINCT r90.customer_id) * 100.0 / COUNT(DISTINCT c.customer_id) AS DECIMAL(6, 1)), 1) AS repeat_rate_90d_pct,
    ROUND(CAST(AVG(l.lifetime_orders) AS DECIMAL(6, 2)), 2)                                    AS avg_orders_per_customer,
    ROUND(CAST(AVG(l.lifetime_revenue) AS DECIMAL(12, 2)), 2)                                   AS avg_lifetime_value,
    ROUND(CAST(AVG(CAST(l.last_order_date - l.first_order_date AS INTEGER)) AS DECIMAL(8, 0)), 0) AS avg_lifespan_days
FROM v_sales_realised c
JOIN lifecycle l         ON c.customer_id = l.customer_id
JOIN first_order_value fov ON c.customer_id = fov.customer_id
LEFT JOIN repeat_90 r90  ON c.customer_id = r90.customer_id
GROUP BY c.acquisition_channel
ORDER BY avg_lifetime_value DESC;

-- C. REPEAT PURCHASE RATE, OVERALL AND BY COHORT YEAR -------------------------
WITH customer_cohort AS (
    SELECT
        customer_id,
        MIN(year)                     AS cohort_year,
        COUNT(DISTINCT order_id)      AS orders
    FROM v_sales_realised
    GROUP BY customer_id
)
SELECT
    'All years'                                   AS cohort,
    COUNT(*)                                       AS customers,
    SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END)    AS repeat_customers,
    ROUND(CAST(SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(6, 1)), 1) AS repeat_purchase_rate_pct,
    ROUND(CAST(AVG(orders) AS DECIMAL(6, 2)), 2)   AS avg_orders_per_customer
FROM customer_cohort
UNION ALL
SELECT
    CAST(cohort_year AS VARCHAR),
    COUNT(*),
    SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END),
    ROUND(CAST(SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(6, 1)), 1),
    ROUND(CAST(AVG(orders) AS DECIMAL(6, 2)), 2)
FROM customer_cohort
GROUP BY cohort_year
ORDER BY cohort;

-- D. ORDERS-PER-CUSTOMER DISTRIBUTION -----------------------------------------
WITH per_customer AS (
    SELECT customer_id, COUNT(DISTINCT order_id) AS orders, SUM(realized_sales) AS revenue
    FROM v_sales_realised
    GROUP BY customer_id
)
SELECT
    CASE
        WHEN orders = 1 THEN '1. One-time buyer'
        WHEN orders = 2 THEN '2. Two orders'
        WHEN orders <= 4 THEN '3. Three to four orders'
        WHEN orders <= 7 THEN '4. Five to seven orders'
        WHEN orders <= 12 THEN '5. Eight to twelve orders'
        ELSE '6. Thirteen or more'
    END                                                                                    AS order_frequency_band,
    COUNT(*)                                                                                AS customers,
    ROUND(CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER () AS DECIMAL(6, 1)), 1)                AS pct_of_customers,
    ROUND(CAST(SUM(revenue) AS DECIMAL(14, 0)), 0)                                           AS lifetime_revenue,
    ROUND(CAST(SUM(revenue) * 100.0 / SUM(SUM(revenue)) OVER () AS DECIMAL(6, 1)), 1)        AS pct_of_revenue,
    ROUND(CAST(AVG(revenue) AS DECIMAL(12, 2)), 2)                                           AS avg_lifetime_value
FROM per_customer
GROUP BY order_frequency_band
ORDER BY order_frequency_band;

-- E. REVENUE CONCENTRATION (TOP 1% / 5% / 10% / 20%) ---------------------------
WITH per_customer AS (
    SELECT customer_id, SUM(realized_sales) AS revenue
    FROM v_sales_realised
    GROUP BY customer_id
),
ranked AS (
    SELECT
        revenue,
        ROW_NUMBER() OVER (ORDER BY revenue DESC) AS revenue_rank,
        COUNT(*) OVER ()                          AS total_customers,
        SUM(revenue) OVER ()                      AS total_revenue
    FROM per_customer
)
SELECT
    band,
    customers_in_band,
    ROUND(CAST(band_revenue AS DECIMAL(14, 0)), 0)                                          AS band_revenue,
    ROUND(CAST(band_revenue / total_revenue * 100 AS DECIMAL(6, 1)), 1)                      AS pct_of_revenue
FROM (
    SELECT 'Top 1%'  AS band, COUNT(*) AS customers_in_band, SUM(revenue) AS band_revenue, MAX(total_revenue) AS total_revenue, 1 AS sort_order
    FROM ranked WHERE revenue_rank <= CEIL(total_customers * 0.01)
    UNION ALL
    SELECT 'Top 5%',  COUNT(*), SUM(revenue), MAX(total_revenue), 2 FROM ranked WHERE revenue_rank <= CEIL(total_customers * 0.05)
    UNION ALL
    SELECT 'Top 10%', COUNT(*), SUM(revenue), MAX(total_revenue), 3 FROM ranked WHERE revenue_rank <= CEIL(total_customers * 0.10)
    UNION ALL
    SELECT 'Top 20%', COUNT(*), SUM(revenue), MAX(total_revenue), 4 FROM ranked WHERE revenue_rank <= CEIL(total_customers * 0.20)
    UNION ALL
    SELECT 'Bottom 80%', COUNT(*), SUM(revenue), MAX(total_revenue), 5 FROM ranked WHERE revenue_rank > CEIL(total_customers * 0.20)
) b
ORDER BY sort_order;

-- F. TOP 25 CUSTOMERS BY LIFETIME VALUE ---------------------------------------
WITH per_customer AS (
    SELECT
        s.customer_id,
        c.segment,
        c.acquisition_channel,
        r.region,
        COUNT(DISTINCT s.order_id)   AS orders,
        SUM(s.realized_sales)        AS lifetime_revenue,
        SUM(s.gross_profit)          AS lifetime_profit,
        MIN(s.date)                  AS first_order,
        MAX(s.date)                  AS last_order
    FROM v_sales_realised s
    JOIN dim_customer c ON s.customer_id = c.customer_id
    JOIN dim_region   r ON s.region_id = r.region_id
    GROUP BY s.customer_id, c.segment, c.acquisition_channel, r.region
)
SELECT
    customer_id,
    segment,
    region,
    acquisition_channel,
    orders,
    ROUND(CAST(lifetime_revenue AS DECIMAL(12, 0)), 0)                                         AS lifetime_revenue,
    ROUND(CAST(lifetime_revenue / orders AS DECIMAL(10, 2)), 2)                                AS revenue_per_order,
    ROUND(CAST(lifetime_profit / NULLIF(lifetime_revenue, 0) * 100 AS DECIMAL(6, 1)), 1)        AS margin_pct,
    first_order,
    last_order,
    CAST(last_order - first_order AS INTEGER)                                                  AS tenure_days,
    CAST(DATE '2025-12-28' - last_order AS INTEGER)                                            AS days_since_last_order
FROM per_customer
ORDER BY lifetime_revenue DESC
LIMIT 25;

-- G. AOV BY SEGMENT AND REGION ------------------------------------------------
SELECT
    c.segment,
    r.region,
    COUNT(DISTINCT s.customer_id)                                                     AS customers,
    COUNT(DISTINCT s.order_id)                                                        AS orders,
    ROUND(CAST(SUM(s.realized_sales) AS DECIMAL(14, 0)), 0)                            AS revenue,
    ROUND(CAST(SUM(s.realized_sales) / COUNT(DISTINCT s.order_id) AS DECIMAL(10, 2)), 2) AS aov,
    ROUND(CAST(SUM(s.realized_sales) / COUNT(DISTINCT s.customer_id) AS DECIMAL(10, 2)), 2) AS revenue_per_customer
FROM v_sales_realised s
JOIN dim_customer c ON s.customer_id = c.customer_id
JOIN dim_region   r ON s.region_id = r.region_id
GROUP BY c.segment, r.region
ORDER BY c.segment, revenue DESC;

-- H. PURCHASE CADENCE: days between consecutive orders ------------------------
WITH order_level AS (
    SELECT DISTINCT order_id, customer_id, date
    FROM v_sales_realised
),
gaps AS (
    SELECT
        customer_id,
        date,
        CAST(date - LAG(date) OVER (PARTITION BY customer_id ORDER BY date) AS INTEGER) AS days_since_previous
    FROM order_level
)
SELECT
    CASE
        WHEN days_since_previous IS NULL THEN 'First order'
        WHEN days_since_previous <= 30  THEN '2. Within 30 days'
        WHEN days_since_previous <= 90  THEN '3. 31-90 days'
        WHEN days_since_previous <= 180 THEN '4. 91-180 days'
        WHEN days_since_previous <= 365 THEN '5. 181-365 days'
        ELSE '6. Over a year'
    END                                                                       AS gap_band,
    COUNT(*)                                                                  AS order_pairs,
    ROUND(CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER () AS DECIMAL(6, 1)), 1)  AS pct_of_repeat_purchases
FROM gaps
GROUP BY gap_band
ORDER BY gap_band;

-- I. DORMANCY: no order in the last 180 days ----------------------------------
WITH customer_state AS (
    SELECT
        s.customer_id,
        c.segment,
        r.region,
        MAX(s.date)                    AS last_order_date,
        COUNT(DISTINCT s.order_id)     AS orders,
        SUM(s.realized_sales)          AS lifetime_revenue
    FROM v_sales_realised s
    JOIN dim_customer c ON s.customer_id = c.customer_id
    JOIN dim_region   r ON s.region_id = r.region_id
    GROUP BY s.customer_id, c.segment, r.region
)
SELECT
    segment,
    region,
    COUNT(*)                                                                                   AS customers,
    SUM(CASE WHEN CAST(DATE '2025-12-28' - last_order_date AS INTEGER) > 180 THEN 1 ELSE 0 END) AS dormant_customers,
    ROUND(CAST(SUM(CASE WHEN CAST(DATE '2025-12-28' - last_order_date AS INTEGER) > 180 THEN 1 ELSE 0 END)
              * 100.0 / COUNT(*) AS DECIMAL(6, 1)), 1)                                          AS dormant_rate_pct,
    ROUND(CAST(SUM(CASE WHEN CAST(DATE '2025-12-28' - last_order_date AS INTEGER) > 180
              THEN lifetime_revenue END) AS DECIMAL(14, 0)), 0)                                 AS dormant_revenue_at_risk
FROM customer_state
GROUP BY segment, region
ORDER BY dormant_customers DESC;
