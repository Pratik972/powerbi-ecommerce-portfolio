-- =============================================================================
-- 02_sales_analysis.sql
-- Power E-commerce Analytics | NorthPeak Commerce
-- Dialect: PostgreSQL 14+ (validated on DuckDB 1.5)
-- =============================================================================
--
-- BUSINESS OBJECTIVE
-- ------------------
-- Before the FY2026 plan is signed off, the CFO needs a defensible answer to
-- three questions: is growth real or discount-driven, which categories and
-- channels carry it, and how concentrated is revenue risk in a few products?
-- This script builds the sales performance layer: trend, growth, mix,
-- seasonality and Pareto concentration.
--
-- SQL LOGIC
-- ---------
--   A. Monthly revenue, orders, AOV with MoM %, 3-month moving average and
--      year-to-date running total (window functions)
--   B. Same-month year-over-year pivot with YoY % (conditional aggregation)
--   C. Quarterly performance and QoQ growth
--   D. Seasonality index per calendar month across three years
--   E. Category and sub-category mix with YoY growth and margin contribution
--   F. Channel mix, AOV and discount depth
--   G. Product Pareto: rank, cumulative revenue share, 80/20 check
--   H. Discount band performance (is discounting buying profitable growth?)
--   I. Trading calendar: promo vs standard, weekday vs weekend
--
-- OUTPUT
-- ------
--   9 result sets feeding the Power BI "Sales Performance" page and the
--   Insights Report.
--
-- KEY FINDINGS
-- ------------
--   * FY2025 net revenue $9,573,165, +18.3% on FY2024 ($8,091,714), after +34.3% in FY2024
--   * AOV is flat across three years ($286.16 -> $289.46 -> $289.88): growth is volume-led
--   * Electronics is 54.0% of revenue at a 10.2% margin, contributing 28.3% of gross profit
--   * Q4 (Oct-Dec) delivers 30.3% of annual revenue against a 25.0% even split
--   * Discount cliff: 15-25% earns 18.0% margin, 25-30% earns 9.7%, 30-40% earns 1.2%,
--     40%+ earns -12.9%
--   * 203 of 405 SKUs (50.1%) generate 80% of revenue
-- =============================================================================


-- A. MONTHLY TREND WITH MoM, MOVING AVERAGE AND RUNNING TOTAL ------------------
WITH monthly AS (
    SELECT
        year,
        month,
        year_month,
        SUM(realized_sales)                             AS revenue,
        COUNT(DISTINCT order_id)                        AS orders,
        SUM(realized_sales) / COUNT(DISTINCT order_id)  AS aov
    FROM v_sales_realised
    GROUP BY year, month, year_month
)
SELECT
    year_month,
    ROUND(CAST(revenue AS DECIMAL(14, 2)), 0)                                          AS revenue,
    orders,
    ROUND(CAST(aov AS DECIMAL(10, 2)), 2)                                              AS aov,
    ROUND(CAST((revenue / LAG(revenue) OVER (ORDER BY year, month) - 1) * 100 AS DECIMAL(8, 2)), 1) AS mom_growth_pct,
    ROUND(CAST(AVG(revenue) OVER (ORDER BY year, month
              ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS DECIMAL(14, 0)), 0)          AS revenue_3m_moving_avg,
    ROUND(CAST(SUM(revenue) OVER (PARTITION BY year ORDER BY month
              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS DECIMAL(14, 0)), 0)  AS ytd_revenue
FROM monthly
ORDER BY year, month;

-- B. SAME-MONTH YEAR-OVER-YEAR PIVOT ------------------------------------------
SELECT
    month,
    month_name,
    ROUND(CAST(SUM(CASE WHEN year = 2023 THEN realized_sales END) AS DECIMAL(14, 0)), 0) AS fy2023,
    ROUND(CAST(SUM(CASE WHEN year = 2024 THEN realized_sales END) AS DECIMAL(14, 0)), 0) AS fy2024,
    ROUND(CAST(SUM(CASE WHEN year = 2025 THEN realized_sales END) AS DECIMAL(14, 0)), 0) AS fy2025,
    ROUND(CAST((SUM(CASE WHEN year = 2025 THEN realized_sales END)
              / NULLIF(SUM(CASE WHEN year = 2024 THEN realized_sales END), 0) - 1) * 100 AS DECIMAL(8, 1)), 1) AS yoy_2025_vs_2024_pct
FROM v_sales_realised
GROUP BY month, month_name
ORDER BY month;

-- C. QUARTERLY PERFORMANCE AND QoQ GROWTH -------------------------------------
WITH q AS (
    SELECT year, quarter,
           SUM(realized_sales)      AS revenue,
           COUNT(DISTINCT order_id) AS orders
    FROM v_sales_realised
    GROUP BY year, quarter
)
SELECT
    CAST(year AS VARCHAR) || '-' || quarter                                        AS year_quarter,
    ROUND(CAST(revenue AS DECIMAL(14, 0)), 0)                                      AS revenue,
    orders,
    ROUND(CAST((revenue / LAG(revenue) OVER (ORDER BY year, quarter) - 1) * 100 AS DECIMAL(8, 1)), 1) AS qoq_growth_pct,
    ROUND(CAST(AVG(revenue) OVER (ORDER BY year, quarter
              ROWS BETWEEN 3 PRECEDING AND CURRENT ROW) AS DECIMAL(14, 0)), 0)      AS revenue_4q_moving_avg
FROM q
ORDER BY year, quarter;

-- D. SEASONALITY: how much bigger is each calendar month than an average month?
WITH m AS (
    SELECT year, month, month_name, SUM(realized_sales) AS revenue
    FROM v_sales_realised GROUP BY year, month, month_name
),
indexed AS (
    SELECT year, month, month_name, revenue,
           revenue / AVG(revenue) OVER (PARTITION BY year) AS seasonal_index
    FROM m
)
SELECT
    month,
    month_name,
    ROUND(CAST(AVG(seasonal_index) AS DECIMAL(6, 3)), 3)                               AS avg_seasonal_index,
    ROUND(CAST(SUM(revenue) AS DECIMAL(14, 0)), 0)                                     AS total_revenue_3y,
    ROUND(CAST(SUM(revenue) * 100.0 / SUM(SUM(revenue)) OVER () AS DECIMAL(6, 2)), 2)  AS pct_of_total_revenue
FROM indexed
GROUP BY month, month_name
ORDER BY avg_seasonal_index DESC;

-- E. CATEGORY MIX, GROWTH AND PROFIT CONTRIBUTION -----------------------------
SELECT
    category,
    ROUND(CAST(SUM(realized_sales) AS DECIMAL(14, 0)), 0)                                          AS revenue,
    ROUND(CAST(SUM(realized_sales) * 100.0 / SUM(SUM(realized_sales)) OVER () AS DECIMAL(6, 2)), 2) AS revenue_share_pct,
    ROUND(CAST(SUM(gross_profit) AS DECIMAL(14, 0)), 0)                                            AS gross_profit,
    ROUND(CAST(SUM(gross_profit) * 100.0 / SUM(SUM(gross_profit)) OVER () AS DECIMAL(6, 2)), 2)     AS profit_share_pct,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)       AS margin_pct,
    ROUND(CAST(AVG(discount_pct) * 100 AS DECIMAL(6, 2)), 2)                                       AS avg_discount_pct,
    ROUND(CAST((SUM(CASE WHEN year = 2025 THEN realized_sales END)
              / NULLIF(SUM(CASE WHEN year = 2024 THEN realized_sales END), 0) - 1) * 100 AS DECIMAL(8, 1)), 1) AS yoy_2025_growth_pct
FROM v_sales_realised
GROUP BY category
ORDER BY revenue DESC;

-- E2. Sub-category detail: where margin problems actually live ------------------
SELECT
    category,
    subcategory,
    ROUND(CAST(SUM(realized_sales) AS DECIMAL(14, 0)), 0)                                    AS revenue,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2) AS margin_pct,
    ROUND(CAST(AVG(discount_pct) * 100 AS DECIMAL(6, 2)), 2)                                 AS avg_discount_pct,
    CASE
        WHEN SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) < 0.10 THEN 'Margin risk'
        WHEN SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) < 0.20 THEN 'Watch'
        ELSE 'Healthy'
    END                                                                                      AS risk_flag
FROM v_sales_realised
GROUP BY category, subcategory
HAVING SUM(realized_sales) > 50000
ORDER BY margin_pct ASC;

-- F. CHANNEL MIX AND DISCOUNT DEPTH -------------------------------------------
SELECT
    channel,
    ROUND(CAST(SUM(realized_sales) AS DECIMAL(14, 0)), 0)                                          AS revenue,
    ROUND(CAST(SUM(realized_sales) * 100.0 / SUM(SUM(realized_sales)) OVER () AS DECIMAL(6, 2)), 2) AS revenue_share_pct,
    COUNT(DISTINCT order_id)                                                                       AS orders,
    ROUND(CAST(SUM(realized_sales) / COUNT(DISTINCT order_id) AS DECIMAL(10, 2)), 2)                AS aov,
    ROUND(CAST(AVG(discount_pct) * 100 AS DECIMAL(6, 2)), 2)                                        AS avg_discount_pct,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)        AS margin_pct,
    ROUND(CAST((SUM(CASE WHEN year = 2025 THEN realized_sales END)
              / NULLIF(SUM(CASE WHEN year = 2024 THEN realized_sales END), 0) - 1) * 100 AS DECIMAL(8, 1)), 1) AS yoy_2025_growth_pct
FROM v_sales_realised
GROUP BY channel
ORDER BY revenue DESC;

-- G. PRODUCT PARETO / CONCENTRATION -------------------------------------------
WITH product_rev AS (
    SELECT
        product_id,
        product_name,
        category,
        SUM(realized_sales) AS revenue,
        SUM(quantity)       AS units,
        SUM(gross_profit)   AS gross_profit
    FROM v_sales_realised
    GROUP BY product_id, product_name, category
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (ORDER BY revenue DESC) AS revenue_rank,
        SUM(revenue) OVER (ORDER BY revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_revenue,
        SUM(revenue) OVER () AS total_revenue,
        COUNT(*) OVER ()     AS total_products
    FROM product_rev
)
SELECT
    revenue_rank,
    product_name,
    category,
    ROUND(CAST(revenue AS DECIMAL(12, 0)), 0)                                                 AS revenue,
    units,
    ROUND(CAST(cumulative_revenue / total_revenue * 100 AS DECIMAL(6, 1)), 1)                  AS cumulative_revenue_pct,
    ROUND(CAST(revenue_rank * 100.0 / total_products AS DECIMAL(6, 2)), 2)                     AS pct_of_catalogue,
    CASE WHEN cumulative_revenue / total_revenue <= 0.80 THEN 'Core (80% of revenue)' ELSE 'Long tail' END AS pareto_band
FROM ranked
ORDER BY revenue_rank
LIMIT 25;

-- G2. How many SKUs does it actually take to reach 80% of revenue?
WITH product_rev AS (
    SELECT product_id, SUM(realized_sales) AS revenue
    FROM v_sales_realised GROUP BY product_id
),
ranked AS (
    SELECT
        product_id,
        ROW_NUMBER() OVER (ORDER BY revenue DESC) AS revenue_rank,
        SUM(revenue) OVER (ORDER BY revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_revenue,
        SUM(revenue) OVER () AS total_revenue,
        COUNT(*) OVER ()     AS total_products
    FROM product_rev
)
SELECT
    MIN(CASE WHEN cumulative_revenue / total_revenue >= 0.80 THEN revenue_rank END) AS products_for_80pct_revenue,
    MAX(total_products)                                                              AS total_products,
    ROUND(CAST(MIN(CASE WHEN cumulative_revenue / total_revenue >= 0.80 THEN revenue_rank END)
         * 100.0 / MAX(total_products) AS DECIMAL(6, 1)), 1)                          AS pct_of_catalogue
FROM ranked;

-- H. DISCOUNT BAND PERFORMANCE ------------------------------------------------
SELECT
    CASE
        WHEN discount_pct < 0.05 THEN '1. 0-5%'
        WHEN discount_pct < 0.15 THEN '2. 5-15%'
        WHEN discount_pct < 0.25 THEN '3. 15-25%'
        WHEN discount_pct < 0.30 THEN '4. 25-30%'
        WHEN discount_pct < 0.40 THEN '5. 30-40%'
        ELSE '6. 40%+'
    END                                                                                       AS discount_band,
    COUNT(*)                                                                                  AS order_lines,
    ROUND(CAST(SUM(realized_sales) AS DECIMAL(14, 0)), 0)                                      AS revenue,
    ROUND(CAST(SUM(realized_sales) * 100.0 / SUM(SUM(realized_sales)) OVER () AS DECIMAL(6, 2)), 2) AS revenue_share_pct,
    ROUND(CAST(SUM(realized_sales) / NULLIF(SUM(quantity), 0) AS DECIMAL(10, 2)), 2)           AS revenue_per_unit,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)   AS margin_pct,
    ROUND(CAST(SUM(discount_amount) AS DECIMAL(14, 0)), 0)                                     AS discount_given
FROM v_sales_realised
GROUP BY discount_band
ORDER BY discount_band;

-- I. TRADING CALENDAR EFFECT --------------------------------------------------
SELECT
    CASE WHEN is_promo_period THEN 'Promo period' ELSE 'Standard trading' END              AS trading_period,
    COUNT(DISTINCT date)                                                                  AS trading_days,
    ROUND(CAST(SUM(realized_sales) / COUNT(DISTINCT date) AS DECIMAL(12, 0)), 0)           AS revenue_per_day,
    ROUND(CAST(AVG(discount_pct) * 100 AS DECIMAL(6, 2)), 2)                               AS avg_discount_pct,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2) AS margin_pct
FROM v_sales_realised
GROUP BY trading_period
UNION ALL
SELECT
    CASE WHEN is_weekend THEN 'Weekend' ELSE 'Weekday' END,
    COUNT(DISTINCT date),
    ROUND(CAST(SUM(realized_sales) / COUNT(DISTINCT date) AS DECIMAL(12, 0)), 0),
    ROUND(CAST(AVG(discount_pct) * 100 AS DECIMAL(6, 2)), 2),
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)
FROM v_sales_realised
GROUP BY (CASE WHEN is_weekend THEN 'Weekend' ELSE 'Weekday' END)
ORDER BY trading_period;
