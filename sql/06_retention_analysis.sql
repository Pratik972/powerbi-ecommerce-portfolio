-- =============================================================================
-- 06_retention_analysis.sql
-- Power E-commerce Analytics | NorthPeak Commerce
-- Dialect: PostgreSQL 14+ (validated on DuckDB 1.5)
-- =============================================================================
--
-- BUSINESS OBJECTIVE
-- ------------------
-- Acquisition costs are rising. The retention team needs proof of where the
-- business leaks customers: which acquisition cohorts decay fastest, how much
-- revenue a cohort is worth over time, and whether customers can be reactivated
-- profitably after going quiet.
--
-- SQL LOGIC
-- ---------
--   A. Cohort assignment (month of first order) and month-index activity matrix
--   B. Average retention curve, month 1 to month 12
--   C. Retention by acquisition channel at M1 / M3 / M6 / M12
--   D. 90-day repeat purchase rate by cohort year
--   E. Monthly active customers split into new vs retained
--   F. Reactivation: customers who returned after a 180+ day silence
--   G. Lapse rate by cohort year
--   H. Cumulative revenue per customer by cohort age (the LTV curve)
--   I. Cohort quality trend: are newer cohorts better or worse?
--
-- OUTPUT
-- ------
--   9 result sets feeding the Power BI "Customer Analytics" retention tab.
--
-- KEY FINDINGS
-- ------------
--   * Average month-1 retention 14.5%, 8.8% by month 3, 4.8% by month 12
--   * 2023 cohorts repurchase more than 2024 cohorts (M6: 39.2% vs 33.4%): acquisition
--     quality is declining, not just acquisition volume
--   * 12-month customer retention 38.0%
--   * Reactivation after 180+ days of silence remains a material revenue source
-- =============================================================================


-- A. COHORT RETENTION MATRIX (long format - pivot in Power BI) ----------------
WITH first_order AS (
    SELECT
        customer_id,
        MIN(date) AS first_order_date,
        DATE_TRUNC('month', MIN(date))::DATE AS cohort_month
    FROM v_sales_realised
    GROUP BY customer_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_customers
    FROM first_order
    GROUP BY cohort_month
),
activity AS (
    SELECT
        f.customer_id,
        f.cohort_month,
        (CAST(EXTRACT(YEAR FROM s.date) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM s.date) AS INTEGER))
        - (CAST(EXTRACT(YEAR FROM f.cohort_month) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM f.cohort_month) AS INTEGER)) AS month_index
    FROM first_order f
    JOIN v_sales_realised s ON s.customer_id = f.customer_id
)
SELECT
    a.cohort_month,
    cs.cohort_customers,
    a.month_index,
    COUNT(DISTINCT a.customer_id)                                                                   AS active_customers,
    ROUND(CAST(COUNT(DISTINCT a.customer_id) * 100.0 / cs.cohort_customers AS DECIMAL(6, 1)), 1)     AS retention_pct
FROM activity a
JOIN cohort_size cs ON a.cohort_month = cs.cohort_month
WHERE a.month_index BETWEEN 0 AND 12
GROUP BY a.cohort_month, cs.cohort_customers, a.month_index
ORDER BY a.cohort_month, a.month_index;

-- B. AVERAGE RETENTION CURVE --------------------------------------------------
WITH first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date,
           DATE_TRUNC('month', MIN(date))::DATE AS cohort_month
    FROM v_sales_realised GROUP BY customer_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_customers FROM first_order GROUP BY cohort_month
),
activity AS (
    SELECT f.customer_id, f.cohort_month,
        (CAST(EXTRACT(YEAR FROM s.date) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM s.date) AS INTEGER))
        - (CAST(EXTRACT(YEAR FROM f.cohort_month) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM f.cohort_month) AS INTEGER)) AS month_index
    FROM first_order f
    JOIN v_sales_realised s ON s.customer_id = f.customer_id
),
monthly AS (
    SELECT a.cohort_month, a.month_index, cs.cohort_customers,
           COUNT(DISTINCT a.customer_id) AS active_customers
    FROM activity a
    JOIN cohort_size cs ON a.cohort_month = cs.cohort_month
    WHERE a.month_index BETWEEN 0 AND 12
    GROUP BY a.cohort_month, a.month_index, cs.cohort_customers
)
SELECT
    month_index,
    ROUND(CAST(AVG(active_customers * 100.0 / cohort_customers) AS DECIMAL(6, 1)), 1) AS avg_retention_pct,
    COUNT(*)                                                                          AS cohorts_observed
FROM monthly
GROUP BY month_index
ORDER BY month_index;

-- C. RETENTION BY ACQUISITION CHANNEL -----------------------------------------
WITH first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date,
           DATE_TRUNC('month', MIN(date))::DATE AS cohort_month
    FROM v_sales_realised GROUP BY customer_id
),
channel AS (
    SELECT DISTINCT customer_id, acquisition_channel
    FROM v_sales_realised
),
activity AS (
    SELECT f.customer_id, f.cohort_month, ch.acquisition_channel,
        (CAST(EXTRACT(YEAR FROM s.date) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM s.date) AS INTEGER))
        - (CAST(EXTRACT(YEAR FROM f.cohort_month) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM f.cohort_month) AS INTEGER)) AS month_index
    FROM first_order f
    JOIN v_sales_realised s  ON s.customer_id = f.customer_id
    JOIN channel ch           ON ch.customer_id = f.customer_id
)
SELECT
    acquisition_channel,
    COUNT(DISTINCT customer_id)                                                                  AS customers,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN month_index >= 1  THEN customer_id END) * 100.0 / COUNT(DISTINCT customer_id) AS DECIMAL(6, 1)), 1) AS m1_retention_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN month_index >= 3  THEN customer_id END) * 100.0 / COUNT(DISTINCT customer_id) AS DECIMAL(6, 1)), 1) AS m3_retention_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN month_index >= 6  THEN customer_id END) * 100.0 / COUNT(DISTINCT customer_id) AS DECIMAL(6, 1)), 1) AS m6_retention_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN month_index >= 12 THEN customer_id END) * 100.0 / COUNT(DISTINCT customer_id) AS DECIMAL(6, 1)), 1) AS m12_retention_pct
FROM activity
GROUP BY acquisition_channel
ORDER BY m3_retention_pct DESC;

-- D. 90-DAY REPEAT PURCHASE RATE BY COHORT YEAR ------------------------------
WITH first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date FROM v_sales_realised GROUP BY customer_id
),
repeat_90 AS (
    SELECT DISTINCT f.customer_id, f.first_order_date
    FROM first_order f
    JOIN v_sales_realised s
      ON s.customer_id = f.customer_id
     AND s.date > f.first_order_date
     AND s.date <= f.first_order_date + INTERVAL '90 days'
)
SELECT
    CAST(EXTRACT(YEAR FROM f.first_order_date) AS VARCHAR)                                         AS cohort_year,
    COUNT(*)                                                                                        AS customers,
    COUNT(r.customer_id)                                                                            AS repeat_within_90d,
    ROUND(CAST(COUNT(r.customer_id) * 100.0 / COUNT(*) AS DECIMAL(6, 1)), 1)                        AS repeat_rate_90d_pct
FROM first_order f
LEFT JOIN repeat_90 r ON f.customer_id = r.customer_id
GROUP BY EXTRACT(YEAR FROM f.first_order_date)
ORDER BY cohort_year;

-- E. MONTHLY ACTIVE CUSTOMERS: NEW vs RETAINED --------------------------------
WITH first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date FROM v_sales_realised GROUP BY customer_id
),
activity AS (
    SELECT s.year_month, s.customer_id, MIN(s.date) AS first_activity_in_month,
           DATE_TRUNC('month', f.first_order_date)::DATE AS cohort_month
    FROM v_sales_realised s
    JOIN first_order f ON s.customer_id = f.customer_id
    GROUP BY s.year_month, s.customer_id, f.first_order_date
)
SELECT
    year_month,
    COUNT(DISTINCT customer_id)                                                                AS active_customers,
    COUNT(DISTINCT CASE WHEN first_activity_in_month >= cohort_month
                         AND first_activity_in_month < cohort_month + INTERVAL '1 month'
                        THEN customer_id END)                                                  AS new_customers,
    COUNT(DISTINCT customer_id)
      - COUNT(DISTINCT CASE WHEN first_activity_in_month >= cohort_month
                             AND first_activity_in_month < cohort_month + INTERVAL '1 month'
                            THEN customer_id END)                                               AS retained_customers
FROM activity
GROUP BY year_month
ORDER BY year_month;

-- F. REACTIVATION: customers who returned after 180+ days of silence ----------
WITH order_level AS (
    SELECT DISTINCT order_id, customer_id, date FROM v_sales_realised
),
gaps AS (
    SELECT
        customer_id,
        order_id,
        date,
        CAST(date - LAG(date) OVER (PARTITION BY customer_id ORDER BY date) AS INTEGER) AS gap_days
    FROM order_level
)
SELECT
    CAST(EXTRACT(YEAR FROM g.date) AS VARCHAR)                                                    AS year_reactivated,
    COUNT(*)                                                                                      AS reactivated_orders,
    COUNT(DISTINCT g.customer_id)                                                                 AS customers_reactivated,
    ROUND(CAST(SUM(s.realized_sales) AS DECIMAL(14, 0)), 0)                                       AS reactivation_revenue,
    ROUND(CAST(AVG(g.gap_days) AS DECIMAL(8, 0)), 0)                                              AS avg_dormancy_days
FROM gaps g
JOIN v_sales_realised s ON s.order_id = g.order_id
WHERE g.gap_days > 180
GROUP BY EXTRACT(YEAR FROM g.date)
ORDER BY year_reactivated;

-- G. LAPSE RATE BY COHORT YEAR (no order for 365+ days) ----------------------
WITH first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date FROM v_sales_realised GROUP BY customer_id
),
last_order AS (
    SELECT customer_id, MAX(date) AS last_order_date, COUNT(DISTINCT order_id) AS orders
    FROM v_sales_realised GROUP BY customer_id
)
SELECT
    CAST(EXTRACT(YEAR FROM f.first_order_date) AS VARCHAR)                                        AS cohort_year,
    COUNT(*)                                                                                      AS customers,
    SUM(CASE WHEN DATE '2025-12-28' - l.last_order_date > 365 AND l.orders = 1 THEN 1 ELSE 0 END)  AS lapsed_after_one_order,
    SUM(CASE WHEN DATE '2025-12-28' - l.last_order_date > 365 THEN 1 ELSE 0 END)                  AS lapsed_customers,
    ROUND(CAST(SUM(CASE WHEN DATE '2025-12-28' - l.last_order_date > 365 THEN 1 ELSE 0 END) * 100.0
              / COUNT(*) AS DECIMAL(6, 1)), 1)                                                     AS lapse_rate_pct,
    ROUND(CAST(AVG(l.orders) AS DECIMAL(6, 2)), 2)                                                 AS avg_orders
FROM first_order f
JOIN last_order l ON f.customer_id = l.customer_id
GROUP BY EXTRACT(YEAR FROM f.first_order_date)
ORDER BY cohort_year;

-- H. LTV CURVE: cumulative revenue per customer by cohort age -----------------
WITH first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date,
           DATE_TRUNC('month', MIN(date))::DATE AS cohort_month
    FROM v_sales_realised GROUP BY customer_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_customers FROM first_order GROUP BY cohort_month
),
activity AS (
    SELECT f.customer_id, f.cohort_month, s.realized_sales,
        (CAST(EXTRACT(YEAR FROM s.date) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM s.date) AS INTEGER))
        - (CAST(EXTRACT(YEAR FROM f.cohort_month) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM f.cohort_month) AS INTEGER)) AS month_index
    FROM first_order f
    JOIN v_sales_realised s ON s.customer_id = f.customer_id
)
SELECT
    month_index,
    ROUND(CAST(SUM(realized_sales) / MAX(cs.cohort_customers) AS DECIMAL(10, 2)), 2)               AS revenue_per_customer_in_month,
    ROUND(CAST(SUM(SUM(realized_sales)) OVER (ORDER BY month_index ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
              / MAX(cs.cohort_customers) AS DECIMAL(10, 2)), 2)                                    AS cumulative_ltv_per_customer
FROM activity a
JOIN cohort_size cs ON a.cohort_month = cs.cohort_month
WHERE month_index BETWEEN 0 AND 12
GROUP BY month_index
ORDER BY month_index;

-- I. COHORT QUALITY TREND (M3 and M6 retention by cohort year) ----------------
WITH first_order AS (
    SELECT customer_id, MIN(date) AS first_order_date,
           DATE_TRUNC('month', MIN(date))::DATE AS cohort_month
    FROM v_sales_realised GROUP BY customer_id
),
activity AS (
    SELECT f.customer_id, f.cohort_month,
        (CAST(EXTRACT(YEAR FROM s.date) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM s.date) AS INTEGER))
        - (CAST(EXTRACT(YEAR FROM f.cohort_month) AS INTEGER) * 12 + CAST(EXTRACT(MONTH FROM f.cohort_month) AS INTEGER)) AS month_index
    FROM first_order f
    JOIN v_sales_realised s ON s.customer_id = f.customer_id
)
SELECT
    CAST(EXTRACT(YEAR FROM cohort_month) AS VARCHAR)                                                AS cohort_year,
    COUNT(DISTINCT customer_id)                                                                      AS customers,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN month_index >= 1 THEN customer_id END) * 100.0
              / COUNT(DISTINCT customer_id) AS DECIMAL(6, 1)), 1)                                    AS m1_retention_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN month_index >= 3 THEN customer_id END) * 100.0
              / COUNT(DISTINCT customer_id) AS DECIMAL(6, 1)), 1)                                    AS m3_retention_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN month_index >= 6 THEN customer_id END) * 100.0
              / COUNT(DISTINCT customer_id) AS DECIMAL(6, 1)), 1)                                    AS m6_retention_pct
FROM activity
WHERE cohort_month < DATE '2025-01-01'   -- only cohorts with 12+ months of observation
GROUP BY EXTRACT(YEAR FROM cohort_month)
ORDER BY cohort_year;
