-- =============================================================================
-- 07_executive_kpis.sql
-- Power E-commerce Analytics | NorthPeak Commerce
-- Dialect: PostgreSQL 14+ (validated on DuckDB 1.5)
-- =============================================================================
--
-- BUSINESS OBJECTIVE
-- ------------------
-- One governed definition of every KPI the executive team is measured on, so
-- that the board pack, the Power BI dashboard and the finance ledger agree.
-- This script is the single source of truth behind the Executive Overview page
-- and the KPI Glossary.
--
-- SQL LOGIC
-- ---------
--   A. Annual KPI scorecard (FY2023 - FY2025)
--   B. FY2025 vs FY2024 KPI comparison with absolute and percentage movement
--   C. Monthly KPI table for trend visuals
--   D. Regional scorecard
--   E. Channel scorecard
--   F. Customer base, retention and concentration
--   G. Data quality and reconciliation summary
--   H. Executive headline metrics (single row)
--
-- OUTPUT
-- ------
--   8 result sets powering the Executive Overview page and the Exec Summary.
--
-- KEY FINDINGS
-- ------------
--   * FY2025: revenue $9,573,165 (+18.3%), gross profit $1,908,408, margin 19.94%,
--     AOV $289.88, active customers 20,059, average discount 17.68%
--   * Revenue per customer rose 1.9% while active customers rose 16.2%: growth is
--     acquisition-led
--   * Repeat purchase rate 50.5%; 12-month retention 38.0%
--   * Top 10% of customers contribute 38.0% of revenue; top 20% contribute 57.2%
--   * Data quality: 140,334 raw lines -> 137,240 clean (-2.20%), 0 unresolved keys
-- =============================================================================


-- A. ANNUAL KPI SCORECARD -----------------------------------------------------
SELECT
    s.year,
    ROUND(CAST(SUM(s.realized_sales) AS DECIMAL(14, 0)), 0)                                        AS net_revenue,
    COUNT(DISTINCT s.order_id)                                                                      AS orders,
    ROUND(CAST(SUM(s.realized_sales) / COUNT(DISTINCT s.order_id) AS DECIMAL(10, 2)), 2)             AS aov,
    ROUND(CAST(SUM(s.gross_profit) AS DECIMAL(14, 0)), 0)                                            AS gross_profit,
    ROUND(CAST(SUM(s.gross_profit) / NULLIF(SUM(s.realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)     AS margin_pct,
    COUNT(DISTINCT s.customer_id)                                                                    AS active_customers,
    ROUND(CAST(SUM(s.realized_sales) / COUNT(DISTINCT s.customer_id) AS DECIMAL(10, 2)), 2)          AS revenue_per_customer,
    ROUND(CAST(AVG(s.discount_pct) * 100 AS DECIMAL(6, 2)), 2)                                       AS avg_discount_pct,
    ROUND(CAST(COUNT(DISTINCT s.order_id) * 1.0 / COUNT(DISTINCT s.customer_id) AS DECIMAL(6, 2)), 2) AS orders_per_customer
FROM v_sales_realised s
GROUP BY s.year
ORDER BY s.year;

-- B. FY2025 vs FY2024 KPI COMPARISON ------------------------------------------
WITH yearly AS (
    SELECT
        year,
        SUM(realized_sales)                                        AS revenue,
        SUM(gross_profit)                                          AS gross_profit,
        COUNT(DISTINCT order_id)                                   AS orders,
        COUNT(DISTINCT customer_id)                                AS customers,
        SUM(realized_sales) / COUNT(DISTINCT order_id)             AS aov,
        SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100   AS margin_pct,
        SUM(realized_sales) / COUNT(DISTINCT customer_id)          AS revenue_per_customer
    FROM v_sales_realised
    GROUP BY year
),
pivoted AS (
    SELECT
        MAX(CASE WHEN year = 2024 THEN revenue END)              AS rev_2024,
        MAX(CASE WHEN year = 2025 THEN revenue END)              AS rev_2025,
        MAX(CASE WHEN year = 2024 THEN gross_profit END)         AS gp_2024,
        MAX(CASE WHEN year = 2025 THEN gross_profit END)         AS gp_2025,
        MAX(CASE WHEN year = 2024 THEN orders END)               AS orders_2024,
        MAX(CASE WHEN year = 2025 THEN orders END)               AS orders_2025,
        MAX(CASE WHEN year = 2024 THEN customers END)            AS cust_2024,
        MAX(CASE WHEN year = 2025 THEN customers END)            AS cust_2025,
        MAX(CASE WHEN year = 2024 THEN aov END)                  AS aov_2024,
        MAX(CASE WHEN year = 2025 THEN aov END)                  AS aov_2025,
        MAX(CASE WHEN year = 2024 THEN margin_pct END)           AS margin_2024,
        MAX(CASE WHEN year = 2025 THEN margin_pct END)           AS margin_2025,
        MAX(CASE WHEN year = 2024 THEN revenue_per_customer END) AS rpc_2024,
        MAX(CASE WHEN year = 2025 THEN revenue_per_customer END) AS rpc_2025
    FROM yearly
)
SELECT 'Net revenue'            AS kpi, ROUND(CAST(rev_2024 AS DECIMAL(14, 0)), 0)             AS fy2024, ROUND(CAST(rev_2025 AS DECIMAL(14, 0)), 0)             AS fy2025, ROUND(CAST(rev_2025 - rev_2024 AS DECIMAL(14, 0)), 0) AS absolute_change, ROUND(CAST((rev_2025 / rev_2024 - 1) * 100 AS DECIMAL(6, 1)), 1) AS pct_change FROM pivoted
UNION ALL
SELECT 'Gross profit',          ROUND(CAST(gp_2024 AS DECIMAL(14, 0)), 0),  ROUND(CAST(gp_2025 AS DECIMAL(14, 0)), 0),  ROUND(CAST(gp_2025 - gp_2024 AS DECIMAL(14, 0)), 0),  ROUND(CAST((gp_2025 / gp_2024 - 1) * 100 AS DECIMAL(6, 1)), 1) FROM pivoted
UNION ALL
SELECT 'Orders',                CAST(orders_2024 AS DECIMAL(14, 0)),        CAST(orders_2025 AS DECIMAL(14, 0)),        CAST(orders_2025 - orders_2024 AS DECIMAL(14, 0)),        ROUND(CAST((orders_2025 * 1.0 / orders_2024 - 1) * 100 AS DECIMAL(6, 1)), 1) FROM pivoted
UNION ALL
SELECT 'Active customers',      CAST(cust_2024 AS DECIMAL(14, 0)),          CAST(cust_2025 AS DECIMAL(14, 0)),          CAST(cust_2025 - cust_2024 AS DECIMAL(14, 0)),            ROUND(CAST((cust_2025 * 1.0 / cust_2024 - 1) * 100 AS DECIMAL(6, 1)), 1) FROM pivoted
UNION ALL
SELECT 'Average order value',   ROUND(CAST(aov_2024 AS DECIMAL(10, 2)), 2), ROUND(CAST(aov_2025 AS DECIMAL(10, 2)), 2), ROUND(CAST(aov_2025 - aov_2024 AS DECIMAL(10, 2)), 2), ROUND(CAST((aov_2025 / aov_2024 - 1) * 100 AS DECIMAL(6, 1)), 1) FROM pivoted
UNION ALL
SELECT 'Gross margin %',        ROUND(CAST(margin_2024 AS DECIMAL(6, 2)), 2), ROUND(CAST(margin_2025 AS DECIMAL(6, 2)), 2), ROUND(CAST(margin_2025 - margin_2024 AS DECIMAL(6, 2)), 2), ROUND(CAST((margin_2025 - margin_2024) AS DECIMAL(6, 2)), 2) FROM pivoted
UNION ALL
SELECT 'Revenue per customer',  ROUND(CAST(rpc_2024 AS DECIMAL(10, 2)), 2), ROUND(CAST(rpc_2025 AS DECIMAL(10, 2)), 2), ROUND(CAST(rpc_2025 - rpc_2024 AS DECIMAL(10, 2)), 2), ROUND(CAST((rpc_2025 / rpc_2024 - 1) * 100 AS DECIMAL(6, 1)), 1) FROM pivoted;

-- C. MONTHLY KPI TABLE --------------------------------------------------------
SELECT
    s.year_month,
    ROUND(CAST(SUM(s.realized_sales) AS DECIMAL(14, 0)), 0)                                          AS revenue,
    COUNT(DISTINCT s.order_id)                                                                        AS orders,
    ROUND(CAST(SUM(s.realized_sales) / COUNT(DISTINCT s.order_id) AS DECIMAL(10, 2)), 2)               AS aov,
    ROUND(CAST(SUM(s.gross_profit) / NULLIF(SUM(s.realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)      AS margin_pct,
    COUNT(DISTINCT s.customer_id)                                                                      AS active_customers,
    ROUND(CAST(AVG(s.discount_pct) * 100 AS DECIMAL(6, 2)), 2)                                         AS avg_discount_pct
FROM v_sales_realised s
GROUP BY s.year_month
ORDER BY s.year_month;

-- D. REGIONAL SCORECARD -------------------------------------------------------
SELECT
    s.region,
    ROUND(CAST(SUM(s.realized_sales) AS DECIMAL(14, 0)), 0)                                            AS revenue,
    ROUND(CAST(SUM(s.realized_sales) * 100.0 / SUM(SUM(s.realized_sales)) OVER () AS DECIMAL(6, 2)), 2) AS revenue_share_pct,
    COUNT(DISTINCT s.order_id)                                                                          AS orders,
    ROUND(CAST(SUM(s.realized_sales) / COUNT(DISTINCT s.order_id) AS DECIMAL(10, 2)), 2)                 AS aov,
    ROUND(CAST(SUM(s.gross_profit) / NULLIF(SUM(s.realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)        AS margin_pct,
    COUNT(DISTINCT s.customer_id)                                                                        AS customers,
    ROUND(CAST((SUM(CASE WHEN s.year = 2025 THEN s.realized_sales END)
              / NULLIF(SUM(CASE WHEN s.year = 2024 THEN s.realized_sales END), 0) - 1) * 100 AS DECIMAL(6, 1)), 1) AS yoy_growth_pct
FROM v_sales_realised s
GROUP BY s.region
ORDER BY revenue DESC;

-- E. CHANNEL SCORECARD --------------------------------------------------------
SELECT
    s.channel,
    ROUND(CAST(SUM(s.realized_sales) AS DECIMAL(14, 0)), 0)                                            AS revenue,
    ROUND(CAST(SUM(s.realized_sales) * 100.0 / SUM(SUM(s.realized_sales)) OVER () AS DECIMAL(6, 2)), 2) AS revenue_share_pct,
    COUNT(DISTINCT s.customer_id)                                                                       AS customers,
    ROUND(CAST(SUM(s.realized_sales) / COUNT(DISTINCT s.order_id) AS DECIMAL(10, 2)), 2)                 AS aov,
    ROUND(CAST(SUM(s.gross_profit) / NULLIF(SUM(s.realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)        AS margin_pct,
    ROUND(CAST(AVG(s.discount_pct) * 100 AS DECIMAL(6, 2)), 2)                                           AS avg_discount_pct
FROM v_sales_realised s
GROUP BY s.channel
ORDER BY revenue DESC;

-- F. CUSTOMER BASE, RETENTION AND CONCENTRATION -------------------------------
WITH per_customer AS (
    SELECT customer_id, SUM(realized_sales) AS revenue, COUNT(DISTINCT order_id) AS orders
    FROM v_sales_realised GROUP BY customer_id
),
ranked AS (
    SELECT revenue, ROW_NUMBER() OVER (ORDER BY revenue DESC) AS revenue_rank,
           COUNT(*) OVER () AS total_customers, SUM(revenue) OVER () AS total_revenue
    FROM per_customer
),
active_2024 AS (SELECT DISTINCT customer_id FROM v_sales_realised WHERE year = 2024),
active_2025 AS (SELECT DISTINCT customer_id FROM v_sales_realised WHERE year = 2025)
SELECT
    (SELECT COUNT(*) FROM per_customer)                                                              AS buying_customers,
    ROUND(CAST((SELECT AVG(revenue) FROM per_customer) AS DECIMAL(10, 2)), 2)                        AS avg_lifetime_value,
    ROUND(CAST((SELECT SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) FROM per_customer) AS DECIMAL(6, 1)), 1) AS repeat_purchase_rate_pct,
    (SELECT COUNT(*) FROM active_2024)                                                               AS customers_active_2024,
    (SELECT COUNT(*) FROM active_2024 a JOIN active_2025 b ON a.customer_id = b.customer_id)          AS retained_into_2025,
    ROUND(CAST((SELECT COUNT(*) FROM active_2024 a JOIN active_2025 b ON a.customer_id = b.customer_id) * 100.0
              / NULLIF((SELECT COUNT(*) FROM active_2024), 0) AS DECIMAL(6, 1)), 1)                  AS yoy_customer_retention_pct,
    ROUND(CAST((SELECT SUM(revenue) FROM ranked WHERE revenue_rank <= CEIL(total_customers * 0.10)) * 100.0
              / NULLIF((SELECT SUM(revenue) FROM per_customer), 0) AS DECIMAL(6, 1)), 1)             AS top_10pct_customer_revenue_share,
    ROUND(CAST((SELECT SUM(revenue) FROM ranked WHERE revenue_rank <= CEIL(total_customers * 0.20)) * 100.0
              / NULLIF((SELECT SUM(revenue) FROM per_customer), 0) AS DECIMAL(6, 1)), 1)             AS top_20pct_customer_revenue_share
;

-- G. DATA QUALITY / RECONCILIATION SUMMARY ------------------------------------
SELECT
    (SELECT COUNT(*) FROM raw_orders)                                    AS raw_order_lines,
    (SELECT COUNT(*) FROM fact_sales)                                    AS clean_order_lines,
    (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM fact_sales) AS rows_removed,
    ROUND(CAST(((SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM fact_sales)) * 100.0
               / (SELECT COUNT(*) FROM raw_orders) AS DECIMAL(6, 2)), 2)  AS pct_removed,
    (SELECT COUNT(*) FROM dim_customer WHERE is_unknown_member = TRUE)    AS unknown_customer_members,
    (SELECT SUM(gross_sales) FROM fact_sales)                            AS clean_gross_sales,
    (SELECT SUM(realized_sales) FROM fact_sales)                         AS clean_net_revenue,
    (SELECT SUM(gross_profit) FROM fact_sales)                           AS clean_gross_profit;

-- H. EXECUTIVE HEADLINE METRICS (single row for the dashboard cards) ----------
SELECT
    ROUND(CAST(SUM(CASE WHEN year = 2025 THEN realized_sales END) AS DECIMAL(14, 0)), 0)                  AS fy2025_revenue,
    ROUND(CAST((SUM(CASE WHEN year = 2025 THEN realized_sales END)
              / NULLIF(SUM(CASE WHEN year = 2024 THEN realized_sales END), 0) - 1) * 100 AS DECIMAL(6, 1)), 1) AS fy2025_yoy_growth_pct,
    ROUND(CAST(SUM(CASE WHEN year = 2025 THEN gross_profit END)
              / NULLIF(SUM(CASE WHEN year = 2025 THEN realized_sales END), 0) * 100 AS DECIMAL(6, 2)), 2) AS fy2025_margin_pct,
    ROUND(CAST(SUM(CASE WHEN year = 2025 THEN realized_sales END)
              / COUNT(DISTINCT CASE WHEN year = 2025 THEN order_id END) AS DECIMAL(10, 2)), 2)            AS fy2025_aov,
    COUNT(DISTINCT CASE WHEN year = 2025 THEN customer_id END)                                            AS fy2025_active_customers,
    ROUND(CAST(AVG(CASE WHEN year = 2025 THEN discount_pct END) * 100 AS DECIMAL(6, 2)), 2)               AS fy2025_avg_discount_pct
FROM v_sales_realised;
