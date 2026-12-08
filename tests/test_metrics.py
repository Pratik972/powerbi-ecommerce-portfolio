"""Assertions on the committed dataset.

Every figure quoted in the README, the Insights Report and the KPI Glossary is
supposed to come from these CSVs. This file is the proof: it recomputes the
headline numbers straight from data/processed/ and fails if the repository no
longer says what the documents say.

Run it after any change to the generator, the SQL or the cleaning logic:

    python tests/test_metrics.py

No pytest needed: it runs on its own and exits non-zero on the first failure.
"""

import os
import sys

import duckdb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed").replace("\\", "/")

EXPECTED = [
    # (label, query, expected)
    ("clean order lines",
     "SELECT COUNT(*) FROM read_csv_auto('{p}/fact_sales.csv')",
     137240),
    ("raw order lines minus clean lines",
     "SELECT 140334 - COUNT(*) FROM read_csv_auto('{p}/fact_sales.csv')",
     3094),
    ("realised revenue, three years",
     "SELECT ROUND(SUM(realized_sales), 0) FROM read_csv_auto('{p}/fact_sales.csv')",
     23689310),
    ("gross profit, three years",
     "SELECT ROUND(SUM(gross_profit), 0) FROM read_csv_auto('{p}/fact_sales.csv')",
     4584589),
    ("FY2025 net revenue",
     "SELECT ROUND(SUM(realized_sales), 0) FROM read_csv_auto('{p}/fact_sales.csv') "
     "WHERE CAST(date_key / 10000 AS INT) = 2025",
     9573165),
    # Total Orders is defined on the realised base. Counting every line gave 35,096
    # for FY2025 and silently moved AOV to $273.
    ("FY2025 realised orders",
     "SELECT COUNT(DISTINCT order_id) FROM read_csv_auto('{p}/fact_sales.csv') "
     "WHERE is_realized AND CAST(date_key / 10000 AS INT) = 2025",
     33023),
    ("empty rows in dim_region",
     "SELECT COUNT(*) FROM read_csv_auto('{p}/dim_region.csv') WHERE region IS NULL OR region = ''",
     0),
    # RFM segments must roll up to the same lifetime revenue as the fact table.
    # The report prints this total next to the segment rows, so any drift here
    # shows up as a table that does not add up.
    ("RFM monetary total equals realised revenue",
     "SELECT ROUND(SUM(monetary), 0) FROM read_csv_auto('{p}/dim_customer_rfm.csv')",
     23689310),
    ("customers with no orders (orphans)",
     "SELECT COUNT(*) FROM read_csv_auto('{p}/fact_sales.csv') f "
     "LEFT JOIN read_csv_auto('{p}/dim_customer.csv') c USING (customer_id) "
     "WHERE c.customer_id IS NULL",
     0),
    ("active customers, FY2025",
     "SELECT COUNT(DISTINCT customer_id) FROM read_csv_auto('{p}/fact_sales.csv') "
     "WHERE is_realized AND CAST(date_key / 10000 AS INT) = 2025",
     20059),
]

# The KPI the dashboard previously duplicated. Lifetime value is gross profit per
# buyer over 24 months, not revenue per customer; this pins the two apart.
DISTINCTNESS = (
    "revenue per customer vs 24-month gross profit per customer",
    "SELECT ROUND(SUM(realized_sales) / COUNT(DISTINCT CASE WHEN is_realized THEN customer_id END), 2), "
    "ROUND(SUM(gross_profit) / COUNT(DISTINCT CASE WHEN is_realized THEN customer_id END), 2) "
    "FROM read_csv_auto('{p}/fact_sales.csv')",
    (610.58, 118.17),
)


def run() -> int:
    con = duckdb.connect()
    failures = []
    for label, query, expected in EXPECTED:
        got = con.sql(query.format(p=PROC)).fetchone()[0]
        ok = got == expected
        print(("  ok   " if ok else "  FAIL ") + f"{label}: {got!r} (expected {expected!r})")
        if not ok:
            failures.append(label)

    label, query, expected = DISTINCTNESS
    got = con.sql(query.format(p=PROC)).fetchone()
    ok = got == expected and got[0] != got[1]
    print(("  ok   " if ok else "  FAIL ") + f"{label}: {got!r} (expected {expected!r})")
    if not ok:
        failures.append(label)

    print()
    if failures:
        print(f"{len(failures)} check(s) failed: {', '.join(failures)}")
        return 1
    print(f"all {len(EXPECTED) + 1} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(run())
