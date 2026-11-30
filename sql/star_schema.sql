-- Star schema for the e-commerce dataset.
-- Portable across DuckDB / PostgreSQL / SQL Server (adjust types if needed).
-- Load the CSVs from ../data/ and then run the views below.

CREATE TABLE dim_customer (
    customer_id    INTEGER PRIMARY KEY,
    customer_name  VARCHAR(120) NOT NULL,
    segment        VARCHAR(40)  NOT NULL,
    country        VARCHAR(60)  NOT NULL,
    state          VARCHAR(60),
    city           VARCHAR(60),
    signup_date    DATE         NOT NULL
);

CREATE TABLE dim_product (
    product_id     INTEGER PRIMARY KEY,
    product_name   VARCHAR(120) NOT NULL,
    category       VARCHAR(60)  NOT NULL,
    sub_category   VARCHAR(60)  NOT NULL,
    unit_cost      DECIMAL(10, 2) NOT NULL,
    list_price     DECIMAL(10, 2) NOT NULL
);

CREATE TABLE dim_date (
    date_key       DATE PRIMARY KEY,
    year           INTEGER NOT NULL,
    quarter        INTEGER NOT NULL,
    quarter_name   VARCHAR(10) NOT NULL,
    month          INTEGER NOT NULL,
    month_name     VARCHAR(10) NOT NULL,
    month_year     VARCHAR(10) NOT NULL,
    month_year_sort INTEGER NOT NULL,
    day_name       VARCHAR(10) NOT NULL,
    is_weekend     BOOLEAN NOT NULL
);

CREATE TABLE fact_sales (
    sales_id       BIGINT PRIMARY KEY,
    order_id       VARCHAR(30) NOT NULL,
    order_date     DATE NOT NULL REFERENCES dim_date(date_key),
    customer_id    INTEGER NOT NULL REFERENCES dim_customer(customer_id),
    product_id     INTEGER NOT NULL REFERENCES dim_product(product_id),
    channel        VARCHAR(30) NOT NULL,
    quantity       INTEGER NOT NULL CHECK (quantity > 0),
    unit_price     DECIMAL(10, 2) NOT NULL,
    discount_pct   DECIMAL(5, 4) NOT NULL CHECK (discount_pct BETWEEN 0 AND 1)
);

-- Business-grain view: one row per order line with cost and margin resolved.
CREATE VIEW v_sales_enriched AS
SELECT
    f.sales_id,
    f.order_id,
    f.order_date,
    d.year,
    d.quarter_name,
    d.month_year,
    d.month_year_sort,
    c.customer_id,
    c.customer_name,
    c.segment,
    c.country,
    p.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    f.channel,
    f.quantity,
    f.unit_price,
    f.discount_pct,
    ROUND(f.quantity * f.unit_price * (1 - f.discount_pct), 2)              AS line_amount,
    ROUND(f.quantity * p.unit_cost, 2)                                      AS line_cost,
    ROUND(f.quantity * f.unit_price * (1 - f.discount_pct)
          - f.quantity * p.unit_cost, 2)                                    AS gross_profit
FROM fact_sales f
JOIN dim_customer c ON c.customer_id = f.customer_id
JOIN dim_product  p ON p.product_id  = f.product_id
JOIN dim_date     d ON d.date_key    = f.order_date;

-- Indexes that matter for the KPI queries in kpi_queries.sql.
CREATE INDEX ix_fact_sales_date     ON fact_sales (order_date);
CREATE INDEX ix_fact_sales_customer ON fact_sales (customer_id);
CREATE INDEX ix_fact_sales_product  ON fact_sales (product_id);
