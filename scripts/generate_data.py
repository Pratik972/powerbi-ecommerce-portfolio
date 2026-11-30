"""Generate a synthetic e-commerce dataset for the Power BI portfolio project.

Output (written to ../data/):
    customers.csv  ~600 rows
    products.csv   ~60 rows
    sales.csv      ~30k rows  (one row per order line)
    dates.csv       669 rows  (date dimension, 2025-01-01 .. 2026-10-31)

The numbers are synthetic but shaped realistically: growth trend, weekday
pattern, Q4 seasonality, discounting that varies by channel, and a repeat
purchase rate that makes cohort / RFM analysis meaningful.

Run from anywhere:  python scripts/generate_data.py
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
OUT = Path(__file__).resolve().parent.parent / "data"

FIRST = ["Ana", "Rahul", "Mei", "Liam", "Sofia", "Noah", "Priya", "Ethan", "Zara",
         "Lucas", "Aisha", "Mateo", "Chloe", "Arjun", "Emma", "Yusuf", "Nina",
         "Diego", "Hana", "Owen", "Leila", "Jonas", "Maya", "Karan", "Elena",
         "Tariq", "Grace", "Felix", "Isha", "Marco"]
LAST = ["Sharma", "Okafor", "Nguyen", "Silva", "Kowalski", "Patel", "Brown",
        "Garcia", "Muller", "Rossi", "Chen", "Ahmed", "Lopez", "Novak", "Kim",
        "Desai", "Walker", "Haddad", "Berg", "Costa"]

# country -> (weight, state, city pool)
GEO = {
    "United States": (0.38, [("California", "San Francisco"), ("Texas", "Austin"),
                             ("New York", "New York"), ("Washington", "Seattle")]),
    "India": (0.22, [("Maharashtra", "Pune"), ("Karnataka", "Bengaluru"),
                     ("Delhi", "New Delhi"), ("Telangana", "Hyderabad")]),
    "United Kingdom": (0.16, [("England", "London"), ("England", "Manchester"),
                              ("Scotland", "Edinburgh")]),
    "Germany": (0.14, [("Bavaria", "Munich"), ("Berlin", "Berlin"),
                       ("Hesse", "Frankfurt")]),
    "Australia": (0.10, [("New South Wales", "Sydney"), ("Victoria", "Melbourne")]),
}

SEGMENTS = [("Consumer", 0.68), ("Corporate", 0.22), ("Home Office", 0.10)]
CHANNELS = [("Web", 0.42), ("Mobile App", 0.28), ("Marketplace", 0.22), ("Retail Partner", 0.08)]

# category -> subcategories, unit cost range, price range
CATALOG = {
    "Electronics": (["Audio", "Wearables", "Accessories"], (25, 400), (49, 899)),
    "Home & Kitchen": (["Cookware", "Small Appliances", "Storage"], (8, 90), (19, 249)),
    "Sports": (["Fitness", "Outdoor", "Apparel"], (6, 70), (15, 189)),
    "Office": (["Furniture", "Stationery", "Tech Accessories"], (5, 220), (12, 499)),
}

START = date(2025, 1, 1)
END = date(2026, 10, 31)


def weighted(pairs):
    names = [p[0] for p in pairs]
    weights = [p[1] for p in pairs]
    return random.choices(names, weights=weights, k=1)[0]


def money(x: float) -> str:
    return f"{x:.2f}"


def main() -> None:
    random.seed(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    # ---------------- products ----------------
    products = []
    pid = 1000
    for category, (subs, cost_rng, price_rng) in CATALOG.items():
        base = list(subs) * 5  # ~15 products per category
        for i, sub in enumerate(base, start=1):
            pid += 1
            cost = round(random.uniform(*cost_rng), 2)
            list_price = round(max(cost * random.uniform(1.6, 3.2), random.uniform(*price_rng)), 2)
            products.append({
                "ProductID": pid,
                "ProductName": f"{sub} {category.split()[0][:4].upper()}-{i:02d}",
                "Category": category,
                "SubCategory": sub,
                "UnitCost": cost,
                "ListPrice": list_price,
            })

    with (OUT / "products.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(products[0]))
        w.writeheader()
        for p in products:
            w.writerow({k: (money(v) if isinstance(v, float) else v) for k, v in p.items()})

    # ---------------- customers ----------------
    customers = []
    for cid in range(1, 601):
        country = weighted([(k, v[0]) for k, v in GEO.items()])
        state, city = random.choice(GEO[country][1])
        signup = START - timedelta(days=random.randint(0, 420))
        customers.append({
            "CustomerID": cid,
            "CustomerName": f"{random.choice(FIRST)} {random.choice(LAST)}",
            "Segment": weighted(SEGMENTS),
            "Country": country,
            "State": state,
            "City": city,
            "SignupDate": signup.isoformat(),
        })

    with (OUT / "customers.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(customers[0]))
        w.writeheader()
        w.writerows(customers)

    # ---------------- date dimension ----------------
    dates = []
    # The dimension covers exactly the fact period. No leading/trailing stub dates, so a
    # Year or Month slicer can never land on a page of blanks.
    d = START
    end = END
    while d <= end:
        dates.append({
            "Date": d.isoformat(),
            "Year": d.year,
            "Quarter": (d.month - 1) // 3 + 1,
            "QuarterName": f"Q{(d.month - 1) // 3 + 1} {d.year}",
            "Month": d.month,
            "MonthName": d.strftime("%b"),
            "MonthYear": d.strftime("%b %Y"),
            "MonthYearSort": d.year * 100 + d.month,
            "DayName": d.strftime("%a"),
            "IsWeekend": str(d.weekday() >= 5).lower(),
        })
        d += timedelta(days=1)

    with (OUT / "dates.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dates[0]))
        w.writeheader()
        w.writerows(dates)

    # ---------------- sales fact ----------------
    # Customer buying propensity: a few heavy buyers, many one-off buyers.
    propensity = {c["CustomerID"]: random.paretovariate(1.6) for c in customers}
    total_prop = sum(propensity.values())
    customer_pool = [c["CustomerID"] for c in customers]

    rows = []
    sale_id = 0
    order_seq = 0
    d = START
    while d <= END:
        # growth ~ 12/month on a base of 9, plus seasonality and weekday effect
        months_in = (d.year - START.year) * 12 + d.month - START.month
        base = 9 + months_in * 0.55
        season = 1.6 if d.month in (11, 12) else (1.15 if d.month in (6, 7) else 1.0)
        weekday = 0.72 if d.weekday() >= 5 else 1.0
        n_orders = max(1, int(round(base * season * weekday * random.uniform(0.7, 1.35))))

        for _ in range(n_orders):
            order_seq += 1
            cust = random.choices(customer_pool, weights=[propensity[c] for c in customer_pool], k=1)[0]
            channel = weighted(CHANNELS)
            n_lines = random.choices([1, 2, 3, 4], weights=[0.55, 0.27, 0.13, 0.05], k=1)[0]

            base_disc = {"Web": 0.07, "Mobile App": 0.09, "Marketplace": 0.14, "Retail Partner": 0.03}[channel]
            for _line in range(n_lines):
                sale_id += 1
                p = random.choice(products)
                qty = random.choices([1, 1, 2, 3, 5], weights=[0.52, 0.2, 0.15, 0.08, 0.05], k=1)[0]
                disc = min(0.45, max(0.0, random.gauss(base_disc, 0.05)))
                price = round(p["ListPrice"] * random.uniform(0.98, 1.04), 2)
                rows.append({
                    "SalesID": sale_id,
                    "OrderID": f"ORD-{d.year}-{order_seq:05d}",
                    "OrderDate": d.isoformat(),
                    "CustomerID": cust,
                    "ProductID": p["ProductID"],
                    "Channel": channel,
                    "Quantity": qty,
                    "UnitPrice": money(price),
                    "DiscountPct": f"{disc:.4f}",
                })
        d += timedelta(days=1)

    with (OUT / "sales.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    lines = sum(r["Quantity"] for r in rows)
    revenue = sum(r["Quantity"] * float(r["UnitPrice"]) * (1 - float(r["DiscountPct"])) for r in rows)
    print(f"customers {len(customers)} | products {len(products)} | dates {len(dates)}")
    print(f"sales lines {len(rows)} | units {lines} | revenue {revenue:,.2f}")


if __name__ == "__main__":
    main()
