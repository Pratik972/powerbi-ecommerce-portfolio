-- =============================================================================
-- 05_profit_analysis.sql
-- Power E-commerce Analytics | NorthPeak Commerce
-- Dialect: PostgreSQL 14+ (validated on DuckDB 1.5)
-- =============================================================================
--
-- BUSINESS OBJECTIVE
-- ------------------
-- Revenue grew 14% in FY2025 but the board is questioning whether that growth
-- created value. This script explains where gross profit is actually made and
-- lost: by category, SKU, channel, region and discount level, including the
-- cost of returns, shipping and paid media.
--
-- SQL LOGIC
-- ---------
--   A. Profit bridge from gross sales to gross profit (discounts, returns,
--      COGS, shipping, reverse logistics)
--   B. Product-level profitability ranking with a revenue threshold
--   C. ABC classification by cumulative revenue contribution
--   D. Discount depth vs realised margin at sub-category level
--   E. Channel x region margin matrix
--   F. Fulfillment cost: shipping and reverse logistics as % of revenue
--   G. Marketing efficiency: ROAS and blended CAC by month and channel
--   H. Returns: rate and profit impact by category and channel
--   I. Negative-margin exposure at line level
--
-- OUTPUT
-- ------
--   9 result sets feeding the Power BI "Profitability" page.
--
-- KEY FINDINGS
-- ------------
--   * Bridge: $32.46M gross sales - 18.0% discounts - 9.0% returns = $23.69M realised;
--     after 79.0% COGS and 1.2% fulfillment cost, gross profit is $4,584,589 (19.35%)
--   * Marketplace: 18.1% of revenue at an 11.3% margin and 25.7% average discount,
--     against 22.7% margin on the Website
--   * ABC: 145 A-SKUs (35.8%) carry 69.9% of revenue; 133 C-SKUs carry 10.0%
--   * 24,126 order lines (17.6%) are loss-making, destroying $205,220 of gross profit
--   * Marketplace ROAS 10.15x (FY2023) -> 8.37x -> 6.13x (FY2025); spend rose 147%
--   * Strongest basket affinities: Cat Supplies + Pet Food (11.42x lift),
--     Dog Supplies + Pet Health (10.03x), Cycling + Outdoor Gear (10.01x)
-- =============================================================================


-- A. PROFIT BRIDGE ------------------------------------------------------------
SELECT
    ROUND(CAST(SUM(gross_sales) AS DECIMAL(14, 0)), 0)                                                    AS gross_sales,
    ROUND(CAST(-SUM(discount_amount) AS DECIMAL(14, 0)), 0)                                               AS discounts,
    ROUND(CAST(SUM(net_sales) AS DECIMAL(14, 0)), 0)                                                      AS net_sales,
    ROUND(CAST(-SUM(CASE WHEN is_realized = FALSE THEN net_sales ELSE 0 END) AS DECIMAL(14, 0)), 0)         AS returns_and_cancellations,
    ROUND(CAST(SUM(realized_sales) AS DECIMAL(14, 0)), 0)                                                  AS realised_revenue,
    ROUND(CAST(-SUM(cogs) AS DECIMAL(14, 0)), 0)                                                           AS cogs,
    ROUND(CAST(-SUM(shipping_cost) AS DECIMAL(14, 0)), 0)                                                  AS shipping_cost,
    ROUND(CAST(-SUM(reverse_logistics_cost) AS DECIMAL(14, 0)), 0)                                         AS reverse_logistics,
    ROUND(CAST(SUM(gross_profit) AS DECIMAL(14, 0)), 0)                                                    AS gross_profit,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)               AS gross_margin_pct
FROM fact_sales;

-- B. PRODUCT PROFITABILITY RANKING (revenue threshold to avoid noise) --------
WITH product AS (
    SELECT
        product_id, product_name, category, subcategory,
        SUM(realized_sales)  AS revenue,
        SUM(gross_profit)    AS gross_profit,
        SUM(quantity)        AS units,
        AVG(discount_pct)    AS avg_discount
    FROM v_sales_realised
    GROUP BY product_id, product_name, category, subcategory
)
SELECT
    product_name,
    category,
    ROUND(CAST(revenue AS DECIMAL(12, 0)), 0)                                                 AS revenue,
    units,
    ROUND(CAST(gross_profit AS DECIMAL(12, 0)), 0)                                            AS gross_profit,
    ROUND(CAST(gross_profit / NULLIF(revenue, 0) * 100 AS DECIMAL(6, 1)), 1)                   AS margin_pct,
    ROUND(CAST(avg_discount * 100 AS DECIMAL(6, 1)), 1)                                        AS avg_discount_pct,
    RANK() OVER (ORDER BY gross_profit DESC)                                                   AS profit_rank,
    CASE WHEN gross_profit < 0 THEN 'Loss-making' ELSE 'Profitable' END                         AS profit_flag
FROM product
WHERE revenue > 10000
ORDER BY gross_profit DESC
LIMIT 20;

-- B2. Loss-making products (must be fixed, repriced or delisted) --------------
WITH product AS (
    SELECT product_id, product_name, category, subcategory,
           SUM(realized_sales) AS revenue, SUM(gross_profit) AS gross_profit, SUM(quantity) AS units
    FROM v_sales_realised
    GROUP BY product_id, product_name, category, subcategory
)
SELECT
    product_name,
    category,
    ROUND(CAST(revenue AS DECIMAL(12, 0)), 0)                            AS revenue,
    units,
    ROUND(CAST(gross_profit AS DECIMAL(12, 0)), 0)                        AS gross_profit,
    ROUND(CAST(gross_profit / NULLIF(revenue, 0) * 100 AS DECIMAL(6, 1)), 1) AS margin_pct
FROM product
WHERE gross_profit < 0 AND revenue > 5000
ORDER BY gross_profit ASC
LIMIT 20;

-- C. ABC CLASSIFICATION BY REVENUE CONTRIBUTION -------------------------------
WITH product AS (
    SELECT product_id, SUM(realized_sales) AS revenue, SUM(gross_profit) AS gross_profit, SUM(quantity) AS units
    FROM v_sales_realised
    GROUP BY product_id
),
classified AS (
    SELECT
        *,
        SUM(revenue) OVER (ORDER BY revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
            / SUM(revenue) OVER () AS cumulative_share
    FROM product
),
abc AS (
    SELECT
        CASE WHEN cumulative_share <= 0.70 THEN 'A - Core'
             WHEN cumulative_share <= 0.90 THEN 'B - Support'
             ELSE 'C - Long tail' END AS abc_class,
        revenue, gross_profit, units
    FROM classified
)
SELECT
    abc_class,
    COUNT(*)                                                                     AS skus,
    ROUND(CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER () AS DECIMAL(6, 1)), 1)     AS pct_of_skus,
    ROUND(CAST(SUM(revenue) AS DECIMAL(14, 0)), 0)                               AS revenue,
    ROUND(CAST(SUM(revenue) * 100.0 / SUM(SUM(revenue)) OVER () AS DECIMAL(6, 1)), 1) AS pct_of_revenue,
    ROUND(CAST(SUM(gross_profit) AS DECIMAL(14, 0)), 0)                          AS gross_profit,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(revenue), 0) * 100 AS DECIMAL(6, 1)), 1) AS margin_pct,
    ROUND(CAST(SUM(units) AS DECIMAL(14, 0)), 0)                                 AS units_sold
FROM abc
GROUP BY abc_class
ORDER BY abc_class;

-- D. DISCOUNT DEPTH vs REALISED MARGIN AT SUB-CATEGORY LEVEL ------------------
SELECT
    subcategory,
    ROUND(CAST(AVG(discount_pct) * 100 AS DECIMAL(6, 2)), 2)                                   AS avg_discount_pct,
    ROUND(CAST(SUM(realized_sales) AS DECIMAL(14, 0)), 0)                                       AS revenue,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)   AS margin_pct,
    ROUND(CAST(SUM(discount_amount) AS DECIMAL(14, 0)), 0)                                      AS discount_cost,
    CASE WHEN AVG(discount_pct) > 0.22 AND SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) < 0.15
         THEN 'Discount dependent' ELSE 'Balanced' END                                           AS pricing_diagnosis
FROM v_sales_realised
GROUP BY subcategory
ORDER BY avg_discount_pct DESC;

-- E. CHANNEL x REGION MARGIN MATRIX -------------------------------------------
SELECT
    region,
    SUM(CASE WHEN channel = 'Website'     THEN realized_sales END) AS website_revenue,
    SUM(CASE WHEN channel = 'Mobile App'  THEN realized_sales END) AS app_revenue,
    SUM(CASE WHEN channel = 'Marketplace' THEN realized_sales END) AS marketplace_revenue,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2) AS blended_margin_pct,
    ROUND(CAST(SUM(CASE WHEN channel = 'Marketplace' THEN gross_profit END)
              / NULLIF(SUM(CASE WHEN channel = 'Marketplace' THEN realized_sales END), 0) * 100 AS DECIMAL(6, 2)), 2) AS marketplace_margin_pct,
    ROUND(CAST(SUM(CASE WHEN channel = 'Website' THEN gross_profit END)
              / NULLIF(SUM(CASE WHEN channel = 'Website' THEN realized_sales END), 0) * 100 AS DECIMAL(6, 2)), 2) AS website_margin_pct
FROM v_sales_realised
GROUP BY region
ORDER BY blended_margin_pct;

-- F. FULFILLMENT COST AS % OF REVENUE ------------------------------------------
SELECT
    region,
    ROUND(CAST(SUM(realized_sales) AS DECIMAL(14, 0)), 0)                                       AS revenue,
    ROUND(CAST(SUM(shipping_cost) AS DECIMAL(14, 0)), 0)                                        AS shipping_cost,
    ROUND(CAST(SUM(shipping_cost) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)  AS shipping_pct_of_revenue,
    ROUND(CAST(SUM(reverse_logistics_cost) AS DECIMAL(14, 0)), 0)                               AS reverse_logistics,
    ROUND(CAST(SUM(shipping_cost) / COUNT(DISTINCT order_id) AS DECIMAL(10, 2)), 2)             AS shipping_per_order,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(realized_sales), 0) * 100 AS DECIMAL(6, 2)), 2)   AS margin_pct
FROM v_sales_realised
GROUP BY region
ORDER BY shipping_pct_of_revenue DESC;

-- G. MARKETING EFFICIENCY: ROAS BY YEAR AND CHANNEL -------------------------
WITH revenue AS (
    SELECT CAST(REPLACE(year_month, '-', '') AS INTEGER) AS month_key,
           region, channel, SUM(realized_sales) AS revenue
    FROM v_sales_realised
    GROUP BY year_month, region, channel
),
spend AS (
    SELECT month_key, region, channel, SUM(spend) AS spend
    FROM fact_marketing_spend
    GROUP BY month_key, region, channel
)
SELECT
    CAST(LEFT(CAST(s.month_key AS VARCHAR), 4) AS INTEGER)                                  AS year,
    s.channel,
    ROUND(CAST(SUM(s.spend) AS DECIMAL(14, 0)), 0)                                           AS marketing_spend,
    ROUND(CAST(SUM(COALESCE(r.revenue, 0)) AS DECIMAL(14, 0)), 0)                            AS revenue,
    ROUND(CAST(SUM(COALESCE(r.revenue, 0)) / NULLIF(SUM(s.spend), 0) AS DECIMAL(6, 2)), 2)    AS roas,
    ROUND(CAST(SUM(COALESCE(r.revenue, 0)) * 0.19 / NULLIF(SUM(s.spend), 0) AS DECIMAL(6, 2)), 2) AS roas_on_gross_margin
FROM spend s
LEFT JOIN revenue r ON s.month_key = r.month_key AND s.region = r.region AND s.channel = r.channel
GROUP BY 1, 2
ORDER BY 1, 2;

-- G2. BLENDED CAC BY REGION AND YEAR ------------------------------------------
WITH spend AS (
    SELECT region,
           CAST(LEFT(CAST(month_key AS VARCHAR), 4) AS INTEGER) AS year,
           SUM(spend) AS spend
    FROM fact_marketing_spend
    GROUP BY region, CAST(LEFT(CAST(month_key AS VARCHAR), 4) AS INTEGER)
),
first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date FROM v_sales_realised GROUP BY customer_id
),
acquired AS (
    SELECT DISTINCT s.customer_id, s.region,
           CAST(EXTRACT(YEAR FROM f.first_order_date) AS INTEGER) AS year
    FROM first_order f
    JOIN v_sales_realised s ON f.customer_id = s.customer_id AND f.first_order_date = s.date
)
SELECT
    a.region,
    CAST(a.year AS VARCHAR)                                                                    AS year,
    COUNT(DISTINCT a.customer_id)                                                               AS new_customers,
    ROUND(CAST(MAX(sp.spend) AS DECIMAL(14, 0)), 0)                                             AS marketing_spend,
    ROUND(CAST(MAX(sp.spend) / NULLIF(COUNT(DISTINCT a.customer_id), 0) AS DECIMAL(10, 2)), 2)   AS cac
FROM acquired a
JOIN spend sp ON sp.region = a.region AND sp.year = a.year
GROUP BY a.region, a.year
ORDER BY a.region, a.year;

-- H. RETURNS: RATE AND PROFIT IMPACT ------------------------------------------
SELECT
    p.category,
    COUNT(*)                                                                                      AS lines,
    SUM(CASE WHEN f.is_returned THEN 1 ELSE 0 END)                                                 AS returned_lines,
    ROUND(CAST(SUM(CASE WHEN f.is_returned THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(6, 2)), 2) AS return_rate_pct,
    ROUND(CAST(SUM(CASE WHEN f.is_returned THEN f.net_sales ELSE 0 END) AS DECIMAL(14, 0)), 0)      AS returned_revenue,
    ROUND(CAST(SUM(f.reverse_logistics_cost) AS DECIMAL(14, 0)), 0)                                 AS reverse_logistics_cost,
    ROUND(CAST(SUM(f.gross_profit) AS DECIMAL(14, 0)), 0)                                           AS net_profit_after_returns
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.category
ORDER BY return_rate_pct DESC;

-- H2. Return rate by channel --------------------------------------------------
SELECT
    channel,
    COUNT(*)                                                                                       AS lines,
    ROUND(CAST(SUM(CASE WHEN is_returned THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(6, 2)), 2) AS return_rate_pct,
    ROUND(CAST(AVG(discount_pct) * 100 AS DECIMAL(6, 2)), 2)                                        AS avg_discount_pct,
    ROUND(CAST(SUM(reverse_logistics_cost) AS DECIMAL(14, 0)), 0)                                    AS reverse_logistics_cost
FROM fact_sales
GROUP BY channel
ORDER BY return_rate_pct DESC;

-- I. MARKET BASKET AFFINITY (sub-category pairs, support and lift) ----------
WITH order_cat AS (
    SELECT DISTINCT order_id, subcategory FROM v_sales_realised
),
pairs AS (
    SELECT a.subcategory AS category_a, b.subcategory AS category_b,
           COUNT(DISTINCT a.order_id) AS orders_together
    FROM order_cat a
    JOIN order_cat b ON a.order_id = b.order_id AND a.subcategory < b.subcategory
    GROUP BY 1, 2
),
totals AS (SELECT COUNT(DISTINCT order_id) AS total_orders FROM v_sales_realised),
cat_orders AS (SELECT subcategory, COUNT(DISTINCT order_id) AS orders FROM order_cat GROUP BY 1)
SELECT
    p.category_a,
    p.category_b,
    p.orders_together,
    ROUND(CAST(p.orders_together * 100.0 / t.total_orders AS DECIMAL(6, 2)), 2)                      AS support_pct,
    -- lift > 1 = bought together more often than chance would predict
    ROUND(CAST((p.orders_together * 1.0 / t.total_orders)
        / ((ca.orders * 1.0 / t.total_orders) * (cb.orders * 1.0 / t.total_orders)) AS DECIMAL(8, 2)), 2) AS lift
FROM pairs p
CROSS JOIN totals t
JOIN cat_orders ca ON p.category_a = ca.subcategory
JOIN cat_orders cb ON p.category_b = cb.subcategory
WHERE p.orders_together >= 500
ORDER BY lift DESC
LIMIT 15;

-- J. NEGATIVE-MARGIN EXPOSURE AT LINE LEVEL ----------------------------------
SELECT
    COUNT(*)                                                                           AS loss_making_lines,
    ROUND(CAST(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM fact_sales) AS DECIMAL(6, 2)), 2) AS pct_of_all_lines,
    ROUND(CAST(SUM(gross_profit) AS DECIMAL(14, 0)), 0)                                 AS profit_destroyed,
    ROUND(CAST(SUM(realized_sales) AS DECIMAL(14, 0)), 0)                               AS revenue_attached,
    COUNT(DISTINCT order_id)                                                            AS orders_affected
FROM fact_sales
WHERE gross_profit < 0;


-- -----------------------------------------------------------------------------
-- H. POWER BI EXTRACT: profit bridge stages
--    One row per stage so the waterfall visual reads a governed table instead of
--    six hand-written constant rows in the report.
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS dim_profit_bridge;
CREATE TABLE dim_profit_bridge AS
WITH b AS (
    SELECT
        SUM(gross_sales)                                                      AS gross_sales,
        -SUM(discount_amount)                                                 AS discounts,
        -SUM(CASE WHEN is_realized = FALSE THEN net_sales ELSE 0 END)         AS returns,
        -SUM(cogs)                                                            AS cogs,
        -(SUM(shipping_cost) + SUM(reverse_logistics_cost))                   AS fulfillment,
        SUM(gross_profit)                                                     AS gross_profit
    FROM fact_sales
)
SELECT * FROM (
    SELECT 1 AS stage_order, 'Gross Sales'                AS stage, gross_sales  AS amount FROM b
    UNION ALL SELECT 2, 'Discounts',                       discounts  FROM b
    UNION ALL SELECT 3, 'Returns & Cancellations',         returns    FROM b
    UNION ALL SELECT 4, 'COGS',                            cogs       FROM b
    UNION ALL SELECT 5, 'Shipping & Reverse Logistics',    fulfillment FROM b
    UNION ALL SELECT 6, 'Gross Profit',                    gross_profit FROM b
) t
ORDER BY stage_order;
