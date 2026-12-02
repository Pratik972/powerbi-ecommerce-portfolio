-- =============================================================================
-- 04_rfm_segmentation.sql
-- Power E-commerce Analytics | NorthPeak Commerce
-- Dialect: PostgreSQL 14+ (validated on DuckDB 1.5)
-- =============================================================================
--
-- BUSINESS OBJECTIVE
-- ------------------
-- CRM runs one campaign to the whole base, which is expensive and increasingly
-- ignored. The business wants a behaviour-based segmentation that tells the
-- retention team who to protect, who to win back and who to stop paying to
-- re-market. RFM (Recency, Frequency, Monetary) is the standard, explainable
-- framework a CFO will accept.
--
-- SQL LOGIC
-- ---------
--   A. Build the RFM snapshot: days since last order, order count, lifetime
--      revenue as at the snapshot date (28-Dec-2025)
--   B. Score each dimension 1-5 with NTILE(5) quintiles (R reversed: recent = 5)
--   C. Assign 10 business segments from the R/F/M score combination
--   D. Segment scorecard: customers, revenue, revenue share, value per customer
--   E. Segment x region matrix (where the value sits geographically)
--   F. Recency x frequency heatmap (the view the CRM team will actually use)
--   G. Year-over-year migration: segment at 28-Dec-2024 -> segment at 28-Dec-2025
--   H. Win-back priority list: high-value customers who have gone quiet
--   I. Campaign treatment per segment (action, owner, expected response)
--
-- OUTPUT
-- ------
--   v_rfm_snapshot (Power BI) + 8 result sets for the Customer Analytics page.
--
-- KEY FINDINGS
-- ------------
--   * Champions: 5,393 customers (13.9%) generating $7,761,264 (32.8% of lifetime revenue)
--   * Cannot Lose Them: 2,988 customers, $3,514,390, average 659 days since last order
--   * At Risk: 5,178 customers, $2,058,846, average 720 days since last order
--   * $5.57M of historical revenue sits in those two lapsed segments
--   * Potential Loyalist is the largest segment by headcount (9,072, 22.2% of revenue):
--     one more order moves them into the Loyal tier
-- =============================================================================


-- A-C. RFM SNAPSHOT VIEW ------------------------------------------------------
CREATE OR REPLACE VIEW v_rfm_snapshot AS
WITH params AS (SELECT DATE '2025-12-28' AS as_of),
base AS (
    SELECT
        s.customer_id,
        CAST(p.as_of - MAX(s.date) AS INTEGER)  AS recency_days,
        COUNT(DISTINCT s.order_id)              AS frequency,
        SUM(s.realized_sales)                   AS monetary,
        SUM(s.gross_profit)                     AS gross_profit,
        MIN(s.date)                             AS first_order_date,
        MAX(s.date)                             AS last_order_date
    FROM v_sales_realised s
    CROSS JOIN params p
    GROUP BY s.customer_id, p.as_of
),
scored AS (
    SELECT
        base.*,
        -- Recency is reversed: the most recent buyer must score 5.
        -- Every ORDER BY ends with customer_id. Without a unique tiebreaker the
        -- quintile boundary is arbitrary for the thousands of customers who share
        -- the same recency/frequency/monetary value, and segment counts change
        -- from run to run. A deterministic tiebreaker makes the snapshot reproducible.
        (6 - NTILE(5) OVER (ORDER BY recency_days ASC, customer_id ASC))    AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC, customer_id ASC)             AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC, customer_id ASC)              AS m_score
    FROM base
)
SELECT
    s.*,
    CAST(r_score AS VARCHAR) || CAST(f_score AS VARCHAR) || CAST(m_score AS VARCHAR) AS rfm_cell,
    CASE
        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4              THEN 'Cannot Lose Them'
        WHEN r_score <= 2 AND f_score >= 3                                THEN 'At Risk'
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4               THEN 'Champions'
        WHEN r_score >= 4 AND f_score >= 3                                THEN 'Loyal Customers'
        WHEN r_score >= 3 AND f_score >= 2                                THEN 'Potential Loyalist'
        WHEN r_score >= 4 AND f_score = 1                                 THEN 'New Customers'
        WHEN r_score = 3  AND f_score = 1                                 THEN 'Promising'
        WHEN r_score = 2  AND f_score >= 2                                THEN 'Need Attention'
        WHEN r_score = 2  AND f_score = 1                                 THEN 'Hibernating'
        ELSE 'Lost'
    END AS rfm_segment
FROM scored s;

-- D. SEGMENT SCORECARD --------------------------------------------------------
SELECT
    rfm_segment,
    COUNT(*)                                                                                AS customers,
    ROUND(CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER () AS DECIMAL(6, 1)), 1)                AS pct_of_customers,
    ROUND(CAST(SUM(monetary) AS DECIMAL(14, 0)), 0)                                          AS revenue,
    ROUND(CAST(SUM(monetary) * 100.0 / SUM(SUM(monetary)) OVER () AS DECIMAL(6, 1)), 1)       AS pct_of_revenue,
    ROUND(CAST(AVG(recency_days) AS DECIMAL(8, 0)), 0)                                        AS avg_recency_days,
    ROUND(CAST(AVG(frequency) AS DECIMAL(6, 2)), 2)                                           AS avg_orders,
    ROUND(CAST(AVG(monetary) AS DECIMAL(12, 0)), 0)                                           AS avg_lifetime_value,
    ROUND(CAST(SUM(gross_profit) / NULLIF(SUM(monetary), 0) * 100 AS DECIMAL(6, 1)), 1)        AS margin_pct,
    ROUND(CAST(AVG(r_score) AS DECIMAL(4, 2)), 2)                                             AS avg_r_score,
    ROUND(CAST(AVG(f_score) AS DECIMAL(4, 2)), 2)                                             AS avg_f_score,
    ROUND(CAST(AVG(m_score) AS DECIMAL(4, 2)), 2)                                             AS avg_m_score
FROM v_rfm_snapshot
GROUP BY rfm_segment
ORDER BY revenue DESC;

-- E. SEGMENT x REGION MATRIX --------------------------------------------------
SELECT
    rfm_segment,
    SUM(CASE WHEN r.region = 'North America' THEN s.monetary END) AS north_america,
    SUM(CASE WHEN r.region = 'Europe'        THEN s.monetary END) AS europe,
    SUM(CASE WHEN r.region = 'APAC'          THEN s.monetary END) AS apac,
    SUM(CASE WHEN r.region = 'LATAM'         THEN s.monetary END) AS latam,
    SUM(CASE WHEN r.region = 'MEA'           THEN s.monetary END) AS mea,
    SUM(s.monetary)                                               AS total_revenue
FROM v_rfm_snapshot s
JOIN v_sales_realised v ON s.customer_id = v.customer_id
JOIN dim_region r       ON v.region_id = r.region_id
GROUP BY rfm_segment
ORDER BY total_revenue DESC;

-- F. RECENCY x FREQUENCY HEATMAP ----------------------------------------------
SELECT
    rfm_segment,
    CASE WHEN recency_days <= 30 THEN '0-30 days'
         WHEN recency_days <= 90 THEN '31-90 days'
         WHEN recency_days <= 180 THEN '91-180 days'
         WHEN recency_days <= 365 THEN '181-365 days'
         ELSE '365+ days' END                                              AS recency_band,
    COUNT(*)                                                               AS customers,
    ROUND(CAST(SUM(monetary) AS DECIMAL(14, 0)), 0)                         AS revenue
FROM v_rfm_snapshot
GROUP BY rfm_segment, recency_band
ORDER BY revenue DESC;

-- G. YEAR-OVER-YEAR SEGMENT MIGRATION ----------------------------------------
CREATE OR REPLACE VIEW v_rfm_prior AS
WITH params AS (SELECT DATE '2024-12-28' AS as_of),
base AS (
    SELECT
        s.customer_id,
        CAST(p.as_of - MAX(s.date) AS INTEGER) AS recency_days,
        COUNT(DISTINCT s.order_id)             AS frequency,
        SUM(s.realized_sales)                  AS monetary
    FROM v_sales_realised s
    CROSS JOIN params p
    WHERE s.date <= p.as_of
    GROUP BY s.customer_id, p.as_of
),
scored AS (
    SELECT base.*,
        (6 - NTILE(5) OVER (ORDER BY recency_days ASC)) AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC)          AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC)           AS m_score
    FROM base
)
SELECT
    customer_id, r_score, f_score, m_score,
    CASE
        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Cannot Lose Them'
        WHEN r_score <= 2 AND f_score >= 3                  THEN 'At Risk'
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 4 AND f_score >= 3                  THEN 'Loyal Customers'
        WHEN r_score >= 3 AND f_score >= 2                  THEN 'Potential Loyalist'
        WHEN r_score >= 4 AND f_score = 1                   THEN 'New Customers'
        WHEN r_score = 3  AND f_score = 1                   THEN 'Promising'
        WHEN r_score = 2  AND f_score >= 2                  THEN 'Need Attention'
        WHEN r_score = 2  AND f_score = 1                   THEN 'Hibernating'
        ELSE 'Lost'
    END AS rfm_segment
FROM scored;

SELECT
    p.rfm_segment                  AS segment_2024,
    c.rfm_segment                  AS segment_2025,
    COUNT(*)                       AS customers,
    ROUND(CAST(SUM(c.monetary) AS DECIMAL(14, 0)), 0) AS revenue_2025
FROM v_rfm_prior p
JOIN v_rfm_snapshot c ON p.customer_id = c.customer_id
GROUP BY p.rfm_segment, c.rfm_segment
HAVING COUNT(*) >= 25
ORDER BY customers DESC;

-- G2. Headline migration: champions retained vs eroded -------------------------
WITH joined AS (
    SELECT p.rfm_segment AS prior_segment, c.rfm_segment AS current_segment, c.monetary
    FROM v_rfm_prior p
    JOIN v_rfm_snapshot c ON p.customer_id = c.customer_id
)
SELECT
    prior_segment,
    COUNT(*)                                                                        AS customers_2024,
    SUM(CASE WHEN current_segment = 'Champions' THEN 1 ELSE 0 END)                  AS still_champions,
    ROUND(CAST(SUM(CASE WHEN current_segment = 'Champions' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(6, 1)), 1) AS champion_retention_pct,
    SUM(CASE WHEN current_segment IN ('At Risk', 'Cannot Lose Them') THEN 1 ELSE 0 END) AS now_at_risk,
    ROUND(CAST(SUM(monetary) AS DECIMAL(14, 0)), 0)                                  AS revenue_2025
FROM joined
GROUP BY prior_segment
ORDER BY customers_2024 DESC;

-- H. WIN-BACK PRIORITY LIST (high value, gone quiet) --------------------------
SELECT
    s.customer_id,
    s.rfm_segment,
    s.recency_days,
    s.frequency,
    ROUND(CAST(s.monetary AS DECIMAL(12, 0)), 0)        AS lifetime_revenue,
    s.first_order_date,
    s.last_order_date,
    c.segment                                           AS customer_type,
    r.region
FROM v_rfm_snapshot s
JOIN dim_customer c ON s.customer_id = c.customer_id
JOIN v_sales_realised v ON s.customer_id = v.customer_id
JOIN dim_region r   ON v.region_id = r.region_id
WHERE s.rfm_segment IN ('At Risk', 'Cannot Lose Them')
ORDER BY s.monetary DESC
LIMIT 25;

-- I. CAMPAIGN TREATMENT PER SEGMENT ------------------------------------------
SELECT
    rfm_segment,
    COUNT(*)                                                                AS customers,
    ROUND(CAST(SUM(monetary) AS DECIMAL(14, 0)), 0)                          AS revenue_exposed,
    CASE rfm_segment
        WHEN 'Champions'           THEN 'Protect: early access, loyalty tier, referral programme'
        WHEN 'Loyal Customers'     THEN 'Grow: cross-sell bundles, subscription conversion'
        WHEN 'Cannot Lose Them'    THEN 'Rescue: personal outreach from account team this week'
        WHEN 'At Risk'             THEN 'Win back: high-value reactivation offer, 20% + free shipping'
        WHEN 'Potential Loyalist'  THEN 'Nurture: second-purchase incentive within 30 days'
        WHEN 'New Customers'       THEN 'Onboard: 7-day welcome journey, category education'
        WHEN 'Promising'           THEN 'Nurture: first repeat purchase voucher'
        WHEN 'Need Attention'      THEN 'Re-engage: category-led email, no discount first'
        WHEN 'Hibernating'         THEN 'Low cost: quarterly digest only'
        ELSE 'Stop paid re-marketing; suppress from CRM sends'
    END                                                                     AS recommended_treatment,
    CASE rfm_segment
        WHEN 'Champions'           THEN 'CRM / Loyalty'
        WHEN 'Loyal Customers'     THEN 'CRM / Merchandising'
        WHEN 'Cannot Lose Them'    THEN 'Account Management'
        WHEN 'At Risk'             THEN 'Retention Team'
        WHEN 'Potential Loyalist'  THEN 'Performance Marketing'
        WHEN 'New Customers'       THEN 'Lifecycle Marketing'
        WHEN 'Promising'           THEN 'Lifecycle Marketing'
        WHEN 'Need Attention'      THEN 'CRM'
        WHEN 'Hibernating'         THEN 'CRM (low cost)'
        ELSE 'None'
    END                                                                     AS owner
FROM v_rfm_snapshot
GROUP BY rfm_segment
ORDER BY revenue_exposed DESC;


-- -----------------------------------------------------------------------------
-- H. POWER BI EXTRACT: customer-level RFM snapshot
--    The semantic model imports this 1:1 with DimCustomer. Scoring and segment
--    rules stay here, in SQL, so the report and the analysis cannot drift apart.
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS dim_customer_rfm;
CREATE TABLE dim_customer_rfm AS
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    gross_profit,
    first_order_date,
    last_order_date,
    r_score,
    f_score,
    m_score,
    rfm_cell,
    rfm_segment
FROM v_rfm_snapshot;
