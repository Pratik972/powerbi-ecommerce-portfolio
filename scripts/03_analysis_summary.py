"""Extract the headline metrics used across the documentation and dashboard mockups."""

import json
import os

import duckdb
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = duckdb.connect(os.path.join(ROOT, "scripts", "_warehouse.duckdb"), read_only=True)
V = "v_sales_realised"


def q(sql):
    return con.execute(sql).df()


out = {}

# --- annual ---------------------------------------------------------------
out["annual"] = q(f"""
SELECT year,
       SUM(realized_sales) AS revenue,
       SUM(gross_profit) AS gross_profit,
       COUNT(DISTINCT order_id) AS orders,
       COUNT(DISTINCT customer_id) AS customers,
       SUM(realized_sales)/COUNT(DISTINCT order_id) AS aov,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct,
       AVG(discount_pct)*100 AS discount_pct
FROM {V} GROUP BY year ORDER BY year
""").to_dict("records")

# --- monthly --------------------------------------------------------------
out["monthly"] = q(f"""
SELECT year_month, MIN(date) AS month_date,
       SUM(realized_sales) AS revenue,
       SUM(gross_profit) AS gross_profit,
       COUNT(DISTINCT order_id) AS orders,
       COUNT(DISTINCT customer_id) AS customers
FROM {V} GROUP BY year_month ORDER BY year_month
""").to_dict("records")

# --- quarterly ------------------------------------------------------------
out["quarterly"] = q(f"""
SELECT CAST(year AS VARCHAR) || '-' || quarter AS yq, year, quarter,
       SUM(realized_sales) AS revenue, SUM(gross_profit) AS profit
FROM {V} GROUP BY year, quarter ORDER BY year, quarter
""").to_dict("records")

# --- category / subcategory ----------------------------------------------
out["category"] = q(f"""
SELECT category, SUM(realized_sales) AS revenue, SUM(gross_profit) AS profit,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct,
       SUM(CASE WHEN year=2025 THEN realized_sales END)/SUM(CASE WHEN year=2024 THEN realized_sales END)*100-100 AS yoy_pct,
       AVG(discount_pct)*100 AS discount_pct,
       COUNT(DISTINCT product_id) AS skus
FROM {V} GROUP BY category ORDER BY revenue DESC
""").to_dict("records")

out["subcategory"] = q(f"""
SELECT category, subcategory, SUM(realized_sales) AS revenue, SUM(gross_profit) AS profit,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct, AVG(discount_pct)*100 AS discount_pct
FROM {V} GROUP BY category, subcategory ORDER BY revenue DESC
""").to_dict("records")

# --- channel / region -----------------------------------------------------
out["channel"] = q(f"""
SELECT channel, SUM(realized_sales) AS revenue, SUM(gross_profit) AS profit,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct,
       AVG(discount_pct)*100 AS discount_pct,
       COUNT(DISTINCT order_id) AS orders,
       SUM(realized_sales)/COUNT(DISTINCT order_id) AS aov
FROM {V} GROUP BY channel ORDER BY revenue DESC
""").to_dict("records")

out["region"] = q(f"""
SELECT region, SUM(realized_sales) AS revenue, SUM(gross_profit) AS profit,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct,
       SUM(shipping_cost)/SUM(realized_sales)*100 AS shipping_pct,
       COUNT(DISTINCT customer_id) AS customers,
       COUNT(DISTINCT order_id) AS orders,
       SUM(realized_sales)/COUNT(DISTINCT order_id) AS aov,
       SUM(CASE WHEN year=2025 THEN realized_sales END)/SUM(CASE WHEN year=2024 THEN realized_sales END)*100-100 AS yoy_pct
FROM {V} GROUP BY region ORDER BY revenue DESC
""").to_dict("records")

out["region_yearly"] = q(f"""
SELECT region, year, SUM(realized_sales) AS revenue,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct
FROM {V} GROUP BY region, year ORDER BY region, year
""").to_dict("records")

# --- discount bands -------------------------------------------------------
out["discount_band"] = q(f"""
SELECT CASE WHEN discount_pct < 0.05 THEN '0-5%'
            WHEN discount_pct < 0.15 THEN '5-15%'
            WHEN discount_pct < 0.25 THEN '15-25%'
            WHEN discount_pct < 0.30 THEN '25-30%'
            WHEN discount_pct < 0.40 THEN '30-40%'
            ELSE '40%+' END AS band,
       COUNT(*) AS lines, SUM(realized_sales) AS revenue,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct,
       SUM(realized_sales)/SUM(quantity) AS revenue_per_unit,
       SUM(discount_amount) AS discount_given
FROM {V} GROUP BY band
ORDER BY CASE band WHEN '0-5%' THEN 1 WHEN '5-15%' THEN 2 WHEN '15-25%' THEN 3
                   WHEN '25-30%' THEN 4 WHEN '30-40%' THEN 5 ELSE 6 END
""").to_dict("records")

# --- pareto / ABC ---------------------------------------------------------
out["pareto"] = q(f"""
WITH pc AS (SELECT customer_id, SUM(realized_sales) rev FROM {V} GROUP BY 1),
r AS (SELECT rev, ROW_NUMBER() OVER (ORDER BY rev DESC) rk, COUNT(*) OVER () n, SUM(rev) OVER () tot FROM pc)
SELECT SUM(CASE WHEN rk <= CEIL(n*0.10) THEN rev END)/MAX(tot)*100 AS top10_share,
       SUM(CASE WHEN rk <= CEIL(n*0.20) THEN rev END)/MAX(tot)*100 AS top20_share,
       SUM(CASE WHEN rk <= CEIL(n*0.01) THEN rev END)/MAX(tot)*100 AS top1_share,
       MAX(n) AS customers
FROM r
""").to_dict("records")[0]

out["product_pareto"] = q(f"""
WITH pr AS (SELECT product_id, SUM(realized_sales) rev FROM {V} GROUP BY 1),
r AS (SELECT rev, ROW_NUMBER() OVER (ORDER BY rev DESC) rk, COUNT(*) OVER () n,
      SUM(rev) OVER (ORDER BY rev DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) cum,
      SUM(rev) OVER () tot FROM pr)
SELECT MIN(CASE WHEN cum/tot >= 0.80 THEN rk END) AS skus_for_80,
       MAX(n) AS total_skus,
       MIN(CASE WHEN cum/tot >= 0.80 THEN rk END)*100.0/MAX(n) AS pct_skus_for_80
FROM r
""").to_dict("records")[0]

out["abc"] = q(f"""
WITH pr AS (SELECT product_id, SUM(realized_sales) rev, SUM(gross_profit) gp, SUM(quantity) u FROM {V} GROUP BY 1),
c AS (SELECT *, SUM(rev) OVER (ORDER BY rev DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)/SUM(rev) OVER () cum FROM pr)
SELECT CASE WHEN cum <= 0.70 THEN 'A - Core' WHEN cum <= 0.90 THEN 'B - Support' ELSE 'C - Long tail' END AS abc_class,
       COUNT(*) AS skus, SUM(rev) AS revenue, SUM(gp) AS profit, SUM(u) AS units
FROM c GROUP BY abc_class ORDER BY abc_class
""").to_dict("records")

# --- products -------------------------------------------------------------
out["top_products"] = q(f"""
SELECT product_name, category, SUM(realized_sales) AS revenue, SUM(gross_profit) AS profit,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct, SUM(quantity) AS units
FROM {V} GROUP BY 1,2 ORDER BY revenue DESC LIMIT 15
""").to_dict("records")

out["loss_products"] = q(f"""
SELECT product_name, category, SUM(realized_sales) AS revenue, SUM(gross_profit) AS profit,
       SUM(gross_profit)/SUM(realized_sales)*100 AS margin_pct
FROM {V} GROUP BY 1,2 HAVING SUM(gross_profit) < 0 AND SUM(realized_sales) > 5000
ORDER BY profit ASC LIMIT 12
""").to_dict("records")

out["negative_lines"] = q("""
SELECT COUNT(*) AS lines, ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM fact_sales),2) AS pct,
       ROUND(SUM(gross_profit),0) AS profit_destroyed, ROUND(SUM(realized_sales),0) AS revenue_attached
FROM fact_sales WHERE gross_profit < 0
""").to_dict("records")[0]

# --- customers / RFM ------------------------------------------------------
out["rfm"] = q("""
SELECT rfm_segment, COUNT(*) AS customers, SUM(monetary) AS revenue,
       AVG(recency_days) AS avg_recency, AVG(frequency) AS avg_orders, AVG(monetary) AS avg_ltv
FROM v_rfm_snapshot GROUP BY 1 ORDER BY revenue DESC
""").to_dict("records")

out["customer"] = q(f"""
WITH pc AS (SELECT customer_id, SUM(realized_sales) rev, COUNT(DISTINCT order_id) o FROM {V} GROUP BY 1),
a24 AS (SELECT DISTINCT customer_id FROM {V} WHERE year=2024),
a25 AS (SELECT DISTINCT customer_id FROM {V} WHERE year=2025)
SELECT (SELECT COUNT(*) FROM pc) AS buyers,
       (SELECT AVG(rev) FROM pc) AS avg_ltv,
       (SELECT SUM(CASE WHEN o>1 THEN 1 ELSE 0 END)*100.0/COUNT(*) FROM pc) AS repeat_rate,
       (SELECT COUNT(*) FROM a24) AS active_24,
       (SELECT COUNT(*) FROM a24 x JOIN a25 y USING(customer_id)) AS retained_25,
       (SELECT COUNT(*) FROM a24 x JOIN a25 y USING(customer_id))*100.0/(SELECT COUNT(*) FROM a24) AS yoy_retention
""").to_dict("records")[0]

out["channel_acq"] = q(f"""
WITH fo AS (SELECT customer_id, MIN(date) fd FROM {V} GROUP BY 1),
lc AS (SELECT customer_id, COUNT(DISTINCT order_id) o, SUM(realized_sales) rev, MAX(date) - MIN(date) span FROM {V} GROUP BY 1),
r90 AS (SELECT DISTINCT s.customer_id FROM {V} s JOIN fo ON s.customer_id=fo.customer_id
        WHERE s.date > fo.fd AND s.date <= fo.fd + INTERVAL '90 days')
SELECT c.acquisition_channel AS channel, COUNT(DISTINCT c.customer_id) AS customers,
       AVG(lc.rev) AS ltv, AVG(lc.o) AS orders, AVG(CAST(lc.span AS INTEGER)) AS lifespan_days,
       COUNT(DISTINCT r90.customer_id)*100.0/COUNT(DISTINCT c.customer_id) AS repeat_90
FROM {V} c JOIN lc ON c.customer_id=lc.customer_id LEFT JOIN r90 ON c.customer_id=r90.customer_id
GROUP BY 1 ORDER BY ltv DESC
""").to_dict("records")

# --- retention ------------------------------------------------------------
out["cohort"] = q(f"""
WITH fo AS (SELECT customer_id, MIN(date) fd, DATE_TRUNC('month', MIN(date))::DATE cm FROM {V} GROUP BY 1),
cs AS (SELECT cm, COUNT(*) n FROM fo GROUP BY cm),
act AS (SELECT f.customer_id, f.cm,
        (EXTRACT(YEAR FROM s.date)*12+EXTRACT(MONTH FROM s.date))-(EXTRACT(YEAR FROM f.cm)*12+EXTRACT(MONTH FROM f.cm)) AS mi
        FROM fo f JOIN {V} s ON s.customer_id=f.customer_id)
SELECT CAST(a.cm AS VARCHAR) AS cohort, cs.n AS cohort_size, a.mi AS month_index,
       COUNT(DISTINCT a.customer_id) AS active,
       COUNT(DISTINCT a.customer_id)*100.0/cs.n AS retention_pct
FROM act a JOIN cs ON a.cm=cs.cm WHERE a.mi BETWEEN 0 AND 12
GROUP BY 1,2,3 ORDER BY 1,3
""").to_dict("records")

out["retention_curve"] = q(f"""
WITH fo AS (SELECT customer_id, MIN(date) fd, DATE_TRUNC('month', MIN(date))::DATE cm FROM {V} GROUP BY 1),
cs AS (SELECT cm, COUNT(*) n FROM fo GROUP BY cm),
act AS (SELECT f.customer_id, f.cm,
        (EXTRACT(YEAR FROM s.date)*12+EXTRACT(MONTH FROM s.date))-(EXTRACT(YEAR FROM f.cm)*12+EXTRACT(MONTH FROM f.cm)) AS mi
        FROM fo f JOIN {V} s ON s.customer_id=f.customer_id),
m AS (SELECT a.cm, a.mi, cs.n, COUNT(DISTINCT a.customer_id) act FROM act a JOIN cs ON a.cm=cs.cm
      WHERE a.mi BETWEEN 0 AND 12 GROUP BY 1,2,3)
SELECT mi AS month_index, AVG(act*100.0/n) AS avg_retention_pct FROM m GROUP BY 1 ORDER BY 1
""").to_dict("records")

out["retention_by_year"] = q(f"""
WITH fo AS (SELECT customer_id, MIN(date) fd, DATE_TRUNC('month', MIN(date))::DATE cm FROM {V} GROUP BY 1),
act AS (SELECT f.customer_id, f.cm,
        (EXTRACT(YEAR FROM s.date)*12+EXTRACT(MONTH FROM s.date))-(EXTRACT(YEAR FROM f.cm)*12+EXTRACT(MONTH FROM f.cm)) AS mi
        FROM fo f JOIN {V} s ON s.customer_id=f.customer_id)
SELECT EXTRACT(YEAR FROM cm) AS cohort_year, COUNT(DISTINCT customer_id) AS customers,
       COUNT(DISTINCT CASE WHEN mi>=1 THEN customer_id END)*100.0/COUNT(DISTINCT customer_id) AS m1,
       COUNT(DISTINCT CASE WHEN mi>=3 THEN customer_id END)*100.0/COUNT(DISTINCT customer_id) AS m3,
       COUNT(DISTINCT CASE WHEN mi>=6 THEN customer_id END)*100.0/COUNT(DISTINCT customer_id) AS m6
FROM act WHERE cm < DATE '2025-01-01' GROUP BY 1 ORDER BY 1
""").to_dict("records")

# --- marketing / returns --------------------------------------------------
out["roas"] = q("""
WITH rev AS (SELECT CAST(REPLACE(year_month,'-','') AS INTEGER) mk, region, channel, SUM(realized_sales) r
             FROM v_sales_realised GROUP BY 1,2,3),
sp AS (SELECT month_key mk, region, channel, SUM(spend) s FROM fact_marketing_spend GROUP BY 1,2,3)
SELECT CAST(LEFT(CAST(sp.mk AS VARCHAR),4) AS INTEGER) AS year, sp.channel,
       SUM(sp.s) AS spend, SUM(COALESCE(rev.r,0)) AS revenue,
       SUM(COALESCE(rev.r,0))/SUM(sp.s) AS roas
FROM sp LEFT JOIN rev ON sp.mk=rev.mk AND sp.region=rev.region AND sp.channel=rev.channel
GROUP BY 1,2 ORDER BY 1,2
""").to_dict("records")

out["returns"] = q("""
SELECT p.category, COUNT(*) AS lines,
       SUM(CASE WHEN f.is_returned THEN 1 ELSE 0 END) AS returned_lines,
       SUM(CASE WHEN f.is_returned THEN 1 ELSE 0 END)*100.0/COUNT(*) AS return_rate,
       SUM(CASE WHEN f.is_returned THEN f.net_sales ELSE 0 END) AS returned_value,
       SUM(f.reverse_logistics_cost) AS reverse_logistics
FROM fact_sales f JOIN dim_product p ON f.product_id=p.product_id
GROUP BY 1 ORDER BY return_rate DESC
""").to_dict("records")

# --- market basket --------------------------------------------------------
out["basket"] = q(f"""
WITH oc AS (SELECT DISTINCT order_id, subcategory FROM {V}),
pairs AS (SELECT a.subcategory ca, b.subcategory cb, COUNT(DISTINCT a.order_id) n
          FROM oc a JOIN oc b ON a.order_id=b.order_id AND a.subcategory < b.subcategory
          GROUP BY 1,2),
tot AS (SELECT COUNT(DISTINCT order_id) n FROM {V}),
co AS (SELECT subcategory, COUNT(DISTINCT order_id) n FROM oc GROUP BY 1)
SELECT p.ca AS category_a, p.cb AS category_b, p.n AS orders_together,
       ROUND(p.n*100.0/tot.n,2) AS support_pct,
       ROUND((p.n*1.0/tot.n)/((a.n*1.0/tot.n)*(b.n*1.0/tot.n)),2) AS lift
FROM pairs p CROSS JOIN tot
JOIN co a ON p.ca=a.subcategory JOIN co b ON p.cb=b.subcategory
WHERE p.n >= 500 ORDER BY lift DESC LIMIT 15
""").to_dict("records")

# --- profit bridge / frequency -------------------------------------------
out["bridge"] = q("""
SELECT ROUND(SUM(gross_sales),0) AS gross_sales, ROUND(-SUM(discount_amount),0) AS discounts,
       ROUND(SUM(net_sales),0) AS net_sales,
       ROUND(-SUM(CASE WHEN is_realized = FALSE THEN net_sales ELSE 0 END),0) AS returns,
       ROUND(SUM(realized_sales),0) AS realized,
       ROUND(-SUM(cogs),0) AS cogs, ROUND(-SUM(shipping_cost),0) AS shipping,
       ROUND(-SUM(reverse_logistics_cost),0) AS reverse_logistics,
       ROUND(SUM(gross_profit),0) AS gross_profit
FROM fact_sales
""").to_dict("records")[0]

out["frequency"] = q(f"""
WITH pc AS (SELECT customer_id, COUNT(DISTINCT order_id) o FROM {V} GROUP BY 1)
SELECT CASE WHEN o = 1 THEN '1 order' WHEN o = 2 THEN '2 orders' WHEN o <= 4 THEN '3-4 orders'
            WHEN o <= 7 THEN '5-7 orders' WHEN o <= 12 THEN '8-12 orders' ELSE '13+ orders' END AS band,
       COUNT(*) AS customers, SUM(o) AS orders
FROM pc GROUP BY band ORDER BY band
""").to_dict("records")

out["region_channel"] = q(f"""
SELECT region, SUM(CASE WHEN channel='Website' THEN realized_sales END) AS website,
       SUM(CASE WHEN channel='Mobile App' THEN realized_sales END) AS app,
       SUM(CASE WHEN channel='Marketplace' THEN realized_sales END) AS marketplace
FROM {V} GROUP BY region ORDER BY region
""").to_dict("records")

# --- data quality ---------------------------------------------------------
out["dq"] = q("""
SELECT (SELECT COUNT(*) FROM raw_orders) AS raw_lines,
       (SELECT COUNT(*) FROM fact_sales) AS clean_lines,
       (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM fact_sales) AS removed,
       (SELECT COUNT(*) FROM dim_customer) AS customers,
       (SELECT COUNT(*) FROM dim_product) AS products
""").to_dict("records")[0]

for key in ("annual", "monthly", "cohort", "rfm", "basket"):
    for row in out[key]:
        for k, v in row.items():
            if hasattr(v, "item"):
                row[k] = v.item()
            elif hasattr(v, "isoformat"):
                row[k] = v.isoformat()
for key in ("pareto", "product_pareto", "customer", "negative_lines", "dq", "bridge"):
    for k, v in out[key].items():
        if hasattr(v, "item"):
            out[key][k] = v.item()

with open(os.path.join(ROOT, "scripts", "_metrics.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2, default=str)

pd.set_option("display.width", 220)
print("=== ANNUAL ===");      print(pd.DataFrame(out["annual"]).round(2).to_string(index=False))
print("\n=== CATEGORY ===");  print(pd.DataFrame(out["category"]).round(1).to_string(index=False))
print("\n=== CHANNEL ===");   print(pd.DataFrame(out["channel"]).round(1).to_string(index=False))
print("\n=== REGION ===");    print(pd.DataFrame(out["region"]).round(1).to_string(index=False))
print("\n=== REGION YEARLY ==="); print(pd.DataFrame(out["region_yearly"]).round(0).to_string(index=False))
print("\n=== RFM ===");       print(pd.DataFrame(out["rfm"]).round(0).to_string(index=False))
print("\n=== RETENTION CURVE ==="); print(pd.DataFrame(out["retention_curve"]).round(1).to_string(index=False))
print("\n=== RETENTION BY YEAR ==="); print(pd.DataFrame(out["retention_by_year"]).round(1).to_string(index=False))
print("\n=== PARETO ===");    print(out["pareto"]); print(out["product_pareto"])
print("\n=== DISCOUNT ===");  print(pd.DataFrame(out["discount_band"]).round(1).to_string(index=False))
print("\n=== ABC ===");       print(pd.DataFrame(out["abc"]).round(0).to_string(index=False))
print("\n=== CUSTOMER ===");  print(out["customer"])
print("\n=== CHANNEL ACQ ==="); print(pd.DataFrame(out["channel_acq"]).round(1).to_string(index=False))
print("\n=== ROAS ===");      print(pd.DataFrame(out["roas"]).round(2).to_string(index=False))
print("\n=== RETURNS ===");   print(pd.DataFrame(out["returns"]).round(2).to_string(index=False))
print("\n=== BASKET ===");    print(pd.DataFrame(out["basket"]).to_string(index=False))
print("\n=== NEGATIVE LINES ==="); print(out["negative_lines"])
print("\n=== TOP PRODUCTS ==="); print(pd.DataFrame(out["top_products"]).round(0).head(10).to_string(index=False))
print("\n=== LOSS PRODUCTS ==="); print(pd.DataFrame(out["loss_products"]).round(1).head(8).to_string(index=False))
print("\n=== COHORT SAMPLE ==="); print(pd.DataFrame(out["cohort"]).head(8).to_string(index=False))
print("\n=== DQ ==="); print(out["dq"])
