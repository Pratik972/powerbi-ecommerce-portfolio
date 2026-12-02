"""
Execute every /sql script against DuckDB (an in-process PostgreSQL-compatible engine)
so the repository is validated, not just written.

- Loads the raw CSV extracts as TEXT staging views (exactly what an ERP export gives you)
- Runs sql/*.sql in numeric order
- Writes each result set to scripts/_outputs/<script>.txt for review
- Exports the cleaned star schema to data/processed/ (the exact tables Power BI reads)

Usage:  python scripts/02_run_sql.py
"""

import glob
import os
import re
import sys

import duckdb
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "scripts", "_warehouse.duckdb")
OUT = os.path.join(ROOT, "scripts", "_outputs")
os.makedirs(OUT, exist_ok=True)

RAW_FILES = {
    "raw_orders": "data/raw/raw_orders.csv",
    "raw_customers": "data/raw/raw_customers.csv",
    "raw_products": "data/raw/raw_products.csv",
    "raw_marketing_spend": "data/raw/raw_marketing_spend.csv",
}

if os.path.exists(DB):
    os.remove(DB)
con = duckdb.connect(DB)

for view, rel in RAW_FILES.items():
    path = os.path.join(ROOT, rel).replace("\\", "/")
    con.execute(
        f"CREATE OR REPLACE VIEW {view} AS "
        f"SELECT * FROM read_csv('{path}', header=true, all_varchar=true)"
    )


def split_statements(script: str):
    parts = re.split(r";\s*(?:\r?\n|$)", script)
    out = []
    for p in parts:
        body = "\n".join(line for line in p.splitlines() if not line.strip().startswith("--")).strip()
        if body:
            out.append(p.strip())
    return out


scripts = sorted(glob.glob(os.path.join(ROOT, "sql", "*.sql")))
failures = 0

for script_path in scripts:
    name = os.path.basename(script_path)
    log = open(os.path.join(OUT, name.replace(".sql", ".txt")), "w", encoding="utf-8")
    sql = open(script_path, encoding="utf-8").read()
    statements = split_statements(sql)
    print(f"\n=== {name} ({len(statements)} statements) ===")
    for idx, stmt in enumerate(statements, start=1):
        try:
            res = con.execute(stmt)
            if res.description is None:
                continue
            df = res.df()
            log.write(f"\n### {name} | statement {idx} | rows={len(df)}\n")
            log.write(df.head(25).to_string(index=False) + "\n")
            print(f"  [{idx}] ok rows={len(df)}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            snippet = " ".join(stmt.split())[:220]
            print(f"  [{idx}] FAILED: {exc}\n      {snippet}")
            log.write(f"\n### {name} | statement {idx} | FAILED: {exc}\n{snippet}\n")
    log.close()

# ---------------------------------------------------------------------------
# Export the cleaned star schema that the SQL just built, so the CSVs in
# data/processed are the SAME tables Power BI and scripts 03-05 read.
# Without this step the processed folder drifts from the validated analysis.
# ---------------------------------------------------------------------------
EXPORTS = {
    "fact_sales": "data/processed/fact_sales.csv",
    "dim_customer": "data/processed/dim_customer.csv",
    "dim_product": "data/processed/dim_product.csv",
    "dim_region": "data/processed/dim_region.csv",
    "dim_date": "data/processed/dim_date.csv",
    "fact_marketing_spend": "data/processed/fact_marketing_spend.csv",
    "dim_customer_rfm": "data/processed/dim_customer_rfm.csv",
    "dim_profit_bridge": "data/processed/dim_profit_bridge.csv",
}

if failures == 0:
    print("\n=== exporting cleaned star schema to data/processed ===")
    for table, rel in EXPORTS.items():
        df = con.execute(f"SELECT * FROM {table}").df()
        path = os.path.join(ROOT, rel)
        df.to_csv(path, index=False)
        print(f"  {table:<22} rows={len(df):>7,}  -> {rel}")

print(f"\nDone. failures={failures}")
sys.exit(1 if failures else 0)
