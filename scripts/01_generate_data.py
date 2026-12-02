"""
Generate a realistic (synthetic) e-commerce dataset for the NorthPeak Commerce case study.

Outputs
-------
data/raw/        raw exports with deliberate data-quality defects (what a source system hands you)
data/processed/  cleaned star-schema tables consumed by SQL + Power BI
data/sample/     a small slice for GitHub browsing

Deterministic (seed = 42) so every number quoted in the documentation is reproducible.
"""

import json
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
PROC = os.path.join(ROOT, "data", "processed")
SAMP = os.path.join(ROOT, "data", "sample")
for _p in (RAW, PROC, SAMP):
    os.makedirs(_p, exist_ok=True)

START_YEAR, END_YEAR = 2023, 2025
MONTHS = [(y, m) for y in range(START_YEAR, END_YEAR + 1) for m in range(1, 13)]
N_MONTHS = len(MONTHS)

# ------------------------------------------------------------------------------
# Reference data
# ------------------------------------------------------------------------------
GEO = {
    "North America": [("United States", 0.78), ("Canada", 0.22)],
    "Europe": [("United Kingdom", 0.34), ("Germany", 0.28), ("France", 0.22), ("Netherlands", 0.16)],
    "APAC": [("India", 0.38), ("Australia", 0.24), ("Japan", 0.22), ("Singapore", 0.16)],
    "LATAM": [("Brazil", 0.62), ("Mexico", 0.38)],
    "MEA": [("United Arab Emirates", 0.55), ("South Africa", 0.45)],
}
REGION_WEIGHTS = {"North America": 0.34, "Europe": 0.27, "APAC": 0.24, "LATAM": 0.09, "MEA": 0.06}
REGION_SHIP_BASE = {"North America": 2.9, "Europe": 3.5, "APAC": 4.4, "LATAM": 7.1, "MEA": 6.2}
REGION_PRICE_FACTOR = {"North America": 1.00, "Europe": 1.03, "APAC": 0.94, "LATAM": 0.90, "MEA": 0.96}

SEGMENTS = [("Consumer", 0.84), ("SMB", 0.11), ("Enterprise", 0.05)]
SEGMENT_ORDER_LIFT = {"Consumer": 1.0, "SMB": 1.8, "Enterprise": 3.0}
SEGMENT_DISCOUNT = {"Consumer": 0.035, "SMB": 0.0, "Enterprise": -0.02}

CHANNELS = [("Website", 0.42), ("Mobile App", 0.38), ("Marketplace", 0.20)]
CHANNEL_DISCOUNT = {"Website": 0.10, "Mobile App": 0.13, "Marketplace": 0.21}
CHANNEL_RETURN_LIFT = {"Website": 1.0, "Mobile App": 1.08, "Marketplace": 1.22}

PAYMENTS = [("Credit Card", 0.38), ("PayPal", 0.21), ("UPI", 0.16), ("Debit Card", 0.15), ("BNPL", 0.10)]

# category: (revenue weight, standard margin, return rate)
CATEGORIES = {
    "Electronics": (0.27, 0.28, 0.085),
    "Apparel & Footwear": (0.22, 0.47, 0.165),
    "Home & Kitchen": (0.18, 0.40, 0.060),
    "Beauty & Personal Care": (0.15, 0.58, 0.040),
    "Sports & Outdoors": (0.10, 0.42, 0.070),
    "Pet Supplies": (0.08, 0.50, 0.030),
}

SUBCATEGORIES = {
    "Electronics": [
        ("Laptops", 650, 2200, 1.0), ("Smartphones", 380, 1400, 1.0), ("Audio", 45, 320, 0.92),
        ("Wearables", 60, 420, 0.9), ("Accessories", 12, 90, 1.18), ("Cameras", 180, 1600, 0.85),
    ],
    "Apparel & Footwear": [
        ("Men's Apparel", 22, 140, 1.0), ("Women's Apparel", 25, 160, 1.05),
        ("Footwear", 45, 260, 1.0), ("Activewear", 30, 150, 1.0), ("Fashion Accessories", 12, 80, 1.15),
    ],
    "Home & Kitchen": [
        ("Cookware", 25, 220, 1.0), ("Small Appliances", 45, 400, 0.95), ("Furniture", 90, 900, 0.7),
        ("Bedding", 30, 180, 0.95), ("Storage & Organisation", 12, 70, 1.15),
    ],
    "Beauty & Personal Care": [
        ("Skincare", 14, 95, 1.0), ("Haircare", 10, 70, 1.05), ("Fragrance", 30, 180, 1.0),
        ("Makeup", 9, 65, 1.1),
    ],
    "Sports & Outdoors": [
        ("Fitness Equipment", 35, 650, 0.8), ("Outdoor Gear", 40, 420, 0.85),
        ("Cycling", 60, 900, 0.75), ("Team Sports", 18, 160, 1.0),
    ],
    "Pet Supplies": [
        ("Dog Supplies", 12, 120, 1.0), ("Cat Supplies", 10, 110, 1.0),
        ("Pet Food", 15, 85, 1.0), ("Pet Health", 12, 70, 1.0),
    ],
}

# subcategory pairs that co-occur in real baskets -> drives market-basket lift
AFFINITY = {
    "Smartphones": ["Accessories", "Wearables"], "Audio": ["Accessories", "Wearables"],
    "Laptops": ["Accessories", "Cameras"], "Cameras": ["Accessories"], "Wearables": ["Accessories"],
    "Cookware": ["Small Appliances", "Storage & Organisation"], "Small Appliances": ["Cookware"],
    "Bedding": ["Storage & Organisation"], "Skincare": ["Makeup"], "Makeup": ["Skincare"],
    "Haircare": ["Skincare"], "Activewear": ["Footwear", "Fitness Equipment"],
    "Footwear": ["Activewear", "Fashion Accessories"], "Fitness Equipment": ["Activewear"],
    "Cycling": ["Outdoor Gear"], "Outdoor Gear": ["Cycling", "Team Sports"],
    "Pet Food": ["Dog Supplies", "Cat Supplies"], "Dog Supplies": ["Pet Food", "Pet Health"],
    "Cat Supplies": ["Pet Food"],
}

FIRST_NAMES = [
    "Aarav", "Emma", "Liam", "Sofia", "Noah", "Ananya", "Lucas", "Mia", "Ethan", "Isabella",
    "Rohan", "Olivia", "Kabir", "Ava", "Arjun", "Charlotte", "Diego", "Amelia", "Mateo", "Priya",
    "Lena", "Jonas", "Chen", "Yuki", "Hiro", "Fatima", "Omar", "Thabo", "Nadia", "Marco",
    "Elena", "Samuel", "Grace", "Daniel", "Chloe", "Rahul", "Neha", "Victor", "Aisha", "Peter",
]
LAST_NAMES = [
    "Sharma", "Johnson", "Müller", "Garcia", "Patel", "Smith", "Silva", "Brown", "Kim", "Dubois",
    "Wilson", "Mehta", "Rossi", "Nguyen", "Clark", "Lopez", "Schmidt", "Kumar", "Taylor", "Haddad",
    "Nkosi", "Tanaka", "Wong", "Fernandes", "Martin", "Singh", "Novak", "Okafor", "Andersen", "Costa",
]
BRANDS = ["Northpeak", "Vantage", "Lumen", "Aero", "Cobalt", "Terra", "Orbit", "Verde", "Nimbus", "Atlas"]
MODEL_WORDS = ["Pro", "Max", "Ultra", "Lite", "Studio", "Classic", "Edge", "Prime", "Air", "Plus"]


def weighted_choice(options):
    labels = [o[0] for o in options]
    probs = np.array([o[1] for o in options], dtype=float)
    return str(rng.choice(labels, p=probs / probs.sum()))


# ------------------------------------------------------------------------------
# Dimensions
# ------------------------------------------------------------------------------
N_CUSTOMERS = 40000
# a mature retailer: much of the book existed before the FY2023 analysis window
signup_year = rng.choice([2021, 2022, 2023, 2024, 2025], size=N_CUSTOMERS,
                         p=[0.30, 0.28, 0.20, 0.12, 0.10])
customers = []
for i in range(1, N_CUSTOMERS + 1):
    region = weighted_choice(list(REGION_WEIGHTS.items()))
    country = weighted_choice(GEO[region])
    year = int(signup_year[i - 1])
    month = int(rng.integers(1, 13)) if year < 2025 else int(rng.integers(1, 7))
    signup = date(year, month, int(rng.integers(1, 29)))
    segment = weighted_choice(SEGMENTS)
    customers.append(dict(
        customer_id=f"CUST-{i:06d}",
        first_name=FIRST_NAMES[i % len(FIRST_NAMES)],
        last_name=LAST_NAMES[(i * 7) % len(LAST_NAMES)],
        signup_date=signup,
        country=country,
        region=region,
        segment=segment,
        acquisition_channel=["Paid Search", "Organic Search", "Social", "Affiliate", "Email", "Marketplace"][
            int(rng.integers(0, 6))],
    ))
dim_customer = pd.DataFrame(customers)
dim_customer["email"] = (
    dim_customer["first_name"].str.lower() + "." + dim_customer["last_name"].str.lower()
    + dim_customer["customer_id"].str[-4:] + "@example.com"
)
cust_region = dict(zip(dim_customer["customer_id"], dim_customer["region"]))
cust_country = dict(zip(dim_customer["customer_id"], dim_customer["country"]))

# Products ---------------------------------------------------------------------
products = []
pid = 0
for cat, subs in SUBCATEGORIES.items():
    n_for_cat = int(round(420 * CATEGORIES[cat][0]))
    per_sub = max(4, n_for_cat // len(subs))
    for sub, lo, hi, w in subs:
        for k in range(per_sub):
            pid += 1
            price = float(np.round(np.exp(rng.uniform(np.log(lo), np.log(hi))), 2))
            margin = CATEGORIES[cat][1] * float(rng.uniform(0.82, 1.18))
            products.append(dict(
                product_id=f"PROD-{pid:05d}",
                sku=f"{cat[:3].upper()}-{sub[:3].upper()}-{pid:05d}",
                product_name=f"{BRANDS[pid % len(BRANDS)]} {sub} {MODEL_WORDS[pid % len(MODEL_WORDS)]} "
                             f"{'V' + str(pid % 9 + 1)}",
                category=cat,
                subcategory=sub,
                brand=BRANDS[pid % len(BRANDS)],
                list_price=price,
                unit_cost=round(price * (1 - margin), 2),
                launch_date=date(int(rng.choice([2021, 2022, 2023, 2023, 2024])), int(rng.integers(1, 13)), 1),
                supplier=f"SUP-{int(rng.integers(1, 26)):03d}",
            ))
dim_product = pd.DataFrame(products)
prod_meta = dim_product.set_index("product_id")

# ------------------------------------------------------------------------------
# Orders: lifetime order count per customer, then dates weighted to the actual
# seasonality and to a modest, decelerating annual demand lift (FY23 -> FY25).
# ------------------------------------------------------------------------------
SEASON = {1: 0.86, 2: 0.82, 3: 0.94, 4: 0.92, 5: 0.98, 6: 1.00,
          7: 1.02, 8: 0.95, 9: 1.03, 10: 1.08, 11: 1.44, 12: 1.32}
YEAR_WEIGHTS = {2023: 1.00, 2024: 0.66, 2025: 0.50}

# lifetime order-count distribution -> repeat purchase rate ~45-50%
ORDER_COUNT_CHOICES = np.array([1, 2, 3, 4, 5, 7, 9, 12, 16, 22], dtype=int)
ORDER_COUNT_PROBS = np.array([0.440, 0.200, 0.120, 0.080, 0.050, 0.035, 0.030, 0.020, 0.010, 0.005])
ORDER_COUNT_PROBS = ORDER_COUNT_PROBS / ORDER_COUNT_PROBS.sum()

cat_by_weight = list(CATEGORIES.keys())
cat_probs = np.array([CATEGORIES[c][0] for c in cat_by_weight], dtype=float)
cat_probs = cat_probs / cat_probs.sum()
sub_lookup = {c: [s[0] for s in v] for c, v in SUBCATEGORIES.items()}
prods_by_sub = {s: dim_product[dim_product.subcategory == s] for s in dim_product.subcategory.unique()}

month_choices = np.arange(1, 13)
month_p = np.array([SEASON[m] for m in month_choices], dtype=float)
month_p = month_p / month_p.sum()
year_choices = np.array([2023, 2024, 2025])
year_p = np.array([YEAR_WEIGHTS[y] for y in year_choices], dtype=float)
year_p = year_p / year_p.sum()

orders = []
order_seq = 0
for row in dim_customer.itertuples(index=False):
    n_orders = int(rng.choice(ORDER_COUNT_CHOICES, p=ORDER_COUNT_PROBS))
    if row.segment != "Consumer":
        n_orders = max(1, int(round(n_orders * SEGMENT_ORDER_LIFT[row.segment] * float(rng.uniform(0.6, 1.3)))))
    # First purchase inside the observable window, then realistic repeat gaps:
    # most customers rebuy within weeks, a minority return months later.
    window_start = max(row.signup_date, date(START_YEAR, 1, 1))
    window_end = date(END_YEAR, 12, 28)
    allowed_years = np.array([y for y in year_choices if date(y, 12, 31) >= window_start])
    w = np.array([YEAR_WEIGHTS[y] for y in allowed_years], dtype=float)
    first_year = int(rng.choice(allowed_years, p=w / w.sum()))
    first_month = int(rng.choice(month_choices, p=month_p))
    first_day = int(rng.integers(1, 29))
    current = max(date(first_year, first_month, first_day), window_start)
    dates = [current]
    for _ in range(n_orders - 1):
        if rng.random() < 0.28:
            gap = int(rng.uniform(150, 520))       # lapsed, then returned
        else:
            gap = int(rng.exponential(62)) + 5     # healthy repurchase cycle
        current = current + timedelta(days=gap)
        if current > window_end:
            break
        dates.append(current)
    dates.sort()

    favourite = str(rng.choice(cat_by_weight, p=cat_probs))
    for od in dates:
        order_seq += 1
        channel = weighted_choice(CHANNELS)
        payment = weighted_choice(PAYMENTS)
        n_lines = 1 + int(rng.random() < 0.42) + int(rng.random() < 0.16)

        chosen_subs = []
        first_sub = str(rng.choice(sub_lookup[favourite])) if rng.random() < 0.62 else str(
            rng.choice(sub_lookup[str(rng.choice(cat_by_weight, p=cat_probs))]))
        chosen_subs.append(first_sub)
        while len(chosen_subs) < n_lines:
            prev = chosen_subs[-1]
            if prev in AFFINITY and rng.random() < 0.62:
                nxt = str(rng.choice(AFFINITY[prev]))
            else:
                cat_of_prev = str(prod_meta.loc[prods_by_sub[prev].iloc[0].product_id, "category"])
                nxt = str(rng.choice(sub_lookup[cat_of_prev]))
            if nxt in chosen_subs:
                nxt = str(rng.choice(sub_lookup[cat_of_prev]))
            chosen_subs.append(nxt)

        for sub in chosen_subs:
            cand = prods_by_sub[sub]
            prod = cand.iloc[int(rng.integers(0, len(cand)))]
            price = float(prod.list_price) * REGION_PRICE_FACTOR[row.region] * float(rng.uniform(0.97, 1.03))
            if price < 80:
                qty = int(rng.integers(1, 5))
            elif price < 300:
                qty = int(rng.integers(1, 3))
            else:
                qty = 1
            promo_bonus = 0.09 if od.month in (11, 12) else (0.02 if od.month == 1 else 0.0)
            disc = CHANNEL_DISCOUNT[channel] + SEGMENT_DISCOUNT[row.segment] + promo_bonus
            disc += float(rng.normal(0, 0.045))
            disc = float(np.clip(disc, 0.0, 0.55))

            return_rate = CATEGORIES[prod.category][2] * CHANNEL_RETURN_LIFT[channel]
            roll = rng.random()
            if roll < 0.035:
                status = "Cancelled"
            elif roll < 0.035 + return_rate * 0.62:
                status = "Returned"
            elif roll < 0.035 + return_rate * 0.62 + 0.014:
                status = "Refunded"
            elif od.year == END_YEAR and od.month == 12 and od.day > 26:
                status = "Shipped"
            else:
                status = "Delivered"

            heavy = sub in ("Furniture", "Fitness Equipment", "Cycling", "Laptops", "Small Appliances")
            order_ship = REGION_SHIP_BASE[row.region] * float(rng.uniform(0.85, 1.20)) * (1.35 if heavy else 1.0)
            ship = round(order_ship / n_lines, 2)

            gross = round(price * qty, 2)
            discount_amount = round(gross * disc, 2)
            net = round(gross - discount_amount, 2)
            cogs = round(float(prod.unit_cost) * qty, 2)
            realized = net if status in ("Delivered", "Shipped") else 0.0
            reverse_logistics = round(ship * 0.8, 2) if status in ("Returned", "Refunded") else 0.0
            gross_profit = round(realized - (cogs if realized else 0.0) - ship - reverse_logistics, 2)

            orders.append(dict(
                order_id=f"ORD-{order_seq:07d}", order_date=od, customer_id=row.customer_id,
                product_id=prod.product_id, quantity=qty, unit_price=round(price, 2),
                discount_pct=round(disc, 4), gross_sales=gross, discount_amount=discount_amount,
                net_sales=net, realized_sales=realized, cogs=cogs if realized else 0.0,
                shipping_cost=ship, reverse_logistics_cost=reverse_logistics, gross_profit=gross_profit,
                order_status=status, channel=channel, payment_method=payment,
                promo_code="" if rng.random() > 0.31 else str(
                    rng.choice(["WELCOME10", "FREESHIP", "BF25", "APP15", "LOYAL20"])),
            ))

fact = pd.DataFrame(orders)
fact["order_date"] = pd.to_datetime(fact["order_date"]).dt.date
print(f"Generated {fact.order_id.nunique():,} orders / {len(fact):,} order lines")

# ------------------------------------------------------------------------------
# Dimension tables for the star schema
# ------------------------------------------------------------------------------
dim_region = pd.DataFrame([
    dict(region_id=f"REG-{i:02d}", region=r, country=c)
    for i, (r, c) in enumerate([(r, c) for r, cl in GEO.items() for c, _ in cl], start=1)
])

dim_date = pd.DataFrame({"full_date": pd.date_range(f"{START_YEAR}-01-01", f"{END_YEAR}-12-31", freq="D")})
dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
dim_date["year"] = dim_date["full_date"].dt.year
dim_date["quarter"] = "Q" + dim_date["full_date"].dt.quarter.astype(str)
dim_date["month"] = dim_date["full_date"].dt.month
dim_date["month_name"] = dim_date["full_date"].dt.strftime("%b")
dim_date["year_month"] = dim_date["full_date"].dt.strftime("%Y-%m")
dim_date["week"] = dim_date["full_date"].dt.isocalendar().week.astype(int)
dim_date["day_of_week"] = dim_date["full_date"].dt.dayofweek + 1
dim_date["day_name"] = dim_date["full_date"].dt.strftime("%a")
dim_date["is_weekend"] = dim_date["full_date"].dt.dayofweek.isin([5, 6])
dim_date["is_promo_period"] = dim_date["month"].isin([11]) | dim_date["full_date"].dt.strftime("%m-%d").isin(
    ["12-26", "12-27"])
dim_date["fiscal_year"] = dim_date["year"]
dim_date = dim_date.rename(columns={"full_date": "date"})
dim_date = dim_date[["date_key", "date", "year", "quarter", "month", "month_name", "year_month",
                     "week", "day_of_week", "day_name", "is_weekend", "is_promo_period", "fiscal_year"]]
dim_date["date"] = pd.to_datetime(dim_date["date"]).dt.date

fact["date_key"] = pd.to_datetime(fact["order_date"]).dt.strftime("%Y%m%d").astype(int)
fact["customer_region"] = fact["customer_id"].map(cust_region)
fact["customer_country"] = fact["customer_id"].map(cust_country)
fact["region_id"] = fact["customer_country"].map(
    {c: rid for c, rid in zip(dim_region["country"], dim_region["region_id"])})

dim_customer_out = dim_customer[["customer_id", "first_name", "last_name", "email", "signup_date",
                                 "country", "region", "segment", "acquisition_channel"]].copy()
dim_customer_out["signup_date"] = pd.to_datetime(dim_customer_out["signup_date"]).dt.date
dim_product_out = dim_product.drop(columns=["brand"]).copy()
dim_product_out["launch_date"] = pd.to_datetime(dim_product_out["launch_date"]).dt.date

# ------------------------------------------------------------------------------
# Marketing spend (month x region x channel) - drives CAC / ROAS analysis
# ------------------------------------------------------------------------------
realized_lines = fact[fact.realized_sales > 0]
monthly = (realized_lines.assign(ym=pd.to_datetime(realized_lines.order_date).dt.strftime("%Y-%m"))
           .groupby(["ym", "customer_region", "channel"], as_index=False)["realized_sales"].sum())
spend_rows = []
for r in monthly.itertuples(index=False):
    year = int(r.ym[:4])
    ratio = {"Website": 0.072, "Mobile App": 0.061, "Marketplace": 0.118}[r.channel]
    ratio *= {2023: 0.92, 2024: 1.0, 2025: 1.13}[year]
    if r.channel == "Marketplace":
        ratio *= {2023: 0.90, 2024: 1.0, 2025: 1.22}[year]
    spend_rows.append(dict(month=r.ym, region=r.customer_region, channel=r.channel,
                           spend=round(float(r.realized_sales) * ratio * float(rng.uniform(0.94, 1.06)), 2)))
marketing = pd.DataFrame(spend_rows)

# ------------------------------------------------------------------------------
# Write processed (clean) files
# ------------------------------------------------------------------------------
fact_out = fact[["order_id", "date_key", "order_date", "customer_id", "product_id", "region_id",
                 "quantity", "unit_price", "discount_pct", "gross_sales", "discount_amount",
                 "net_sales", "realized_sales", "cogs", "shipping_cost", "reverse_logistics_cost",
                 "gross_profit", "order_status", "channel", "payment_method", "promo_code"]]
fact_out.to_csv(os.path.join(PROC, "fact_sales.csv"), index=False)
dim_customer_out.to_csv(os.path.join(PROC, "dim_customer.csv"), index=False)
dim_product_out.to_csv(os.path.join(PROC, "dim_product.csv"), index=False)
dim_date.to_csv(os.path.join(PROC, "dim_date.csv"), index=False)
dim_region.to_csv(os.path.join(PROC, "dim_region.csv"), index=False)
marketing.to_csv(os.path.join(PROC, "fact_marketing_spend.csv"), index=False)

# ------------------------------------------------------------------------------
# Raw exports with deliberate data-quality defects
# ------------------------------------------------------------------------------
raw = fact_out.copy()
raw["region"] = raw["customer_id"].map(cust_region)
raw = raw.drop(columns=["region_id", "date_key"])

dupes = raw.sample(frac=0.015, random_state=SEED)          # export ran twice for a batch
raw = pd.concat([raw, dupes], ignore_index=True)

variant_map = {"Delivered": ["Delivered", "delivered", "DELIVERED", "Delivered "],
               "Returned": ["Returned", "returned", "RETURNED"]}
raw["order_status"] = raw["order_status"].map(
    lambda s: str(rng.choice(variant_map.get(s, [s]))) if rng.random() < 0.30 else s)


def messy_region(r):
    options = {"APAC": ["APAC", "apac", "Asia Pacific", " APAC "],
               "Europe": ["Europe", "EU", "europe"],
               "North America": ["North America", "NA", "north america"],
               "LATAM": ["LATAM", "LatAm", "Latin America"],
               "MEA": ["MEA", "Middle East & Africa", "mea"]}
    return str(rng.choice(options.get(r, [r]))) if rng.random() < 0.22 else r


raw["region"] = [messy_region(cust_region[c]) for c in raw["customer_id"]]
raw["payment_method"] = raw["payment_method"].map(
    lambda p: str(rng.choice([p, p.lower(), p.upper()])) if rng.random() < 0.18 else p)

idx = rng.choice(raw.index, size=int(len(raw) * 0.02), replace=False)
raw.loc[idx, "promo_code"] = np.nan
idx = rng.choice(raw.index, size=int(len(raw) * 0.004), replace=False)
raw.loc[idx, "quantity"] = np.nan
idx = rng.choice(raw.index, size=int(len(raw) * 0.003), replace=False)
raw.loc[idx, "shipping_cost"] = np.nan
idx = rng.choice(raw.index, size=int(len(raw) * 0.002), replace=False)
raw.loc[idx, "unit_price"] = 0.0

price_as_text = raw["unit_price"].astype(str)
mask = rng.random(len(raw)) < 0.05
price_as_text[mask] = ["$" + f"{v:,.2f}" for v in raw.loc[mask, "unit_price"]]
raw["unit_price"] = price_as_text

idx = rng.choice(raw.index, size=40, replace=False)
raw.loc[idx, "customer_id"] = "CUST-999999"                 # orphan ids

raw["product_id"] = raw["product_id"].astype(str).str.strip()
raw["order_date"] = raw["order_date"].astype(str)
raw["order_date"] = raw["order_date"].map(lambda d: "" if rng.random() < 0.0015 else d)

raw = raw.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
raw.to_csv(os.path.join(RAW, "raw_orders.csv"), index=False)

raw_customers = dim_customer_out.copy()
raw_customers["region"] = raw_customers["region"].map(messy_region)
raw_customers["email"] = raw_customers["email"].map(
    lambda e: np.nan if rng.random() < 0.04 else (e.upper() if rng.random() < 0.06 else e))
raw_customers["segment"] = raw_customers["segment"].map(
    lambda s: str(rng.choice([s, s.lower(), s.upper()])) if rng.random() < 0.15 else s)
raw_customers = pd.concat([raw_customers, raw_customers.sample(frac=0.02, random_state=SEED)], ignore_index=True)
raw_customers.to_csv(os.path.join(RAW, "raw_customers.csv"), index=False)

raw_products = dim_product_out.copy()
idx = rng.choice(raw_products.index, size=12, replace=False)
raw_products.loc[idx, "category"] = np.nan
idx = rng.choice(raw_products.index, size=18, replace=False)
raw_products.loc[idx, "unit_cost"] = 0.0
raw_products["product_name"] = raw_products["product_name"].map(
    lambda n: n + " " if rng.random() < 0.08 else n)
raw_products = pd.concat([raw_products, raw_products.sample(frac=0.015, random_state=SEED)], ignore_index=True)
raw_products.to_csv(os.path.join(RAW, "raw_products.csv"), index=False)

marketing.to_csv(os.path.join(RAW, "raw_marketing_spend.csv"), index=False)

# ------------------------------------------------------------------------------
# Sample slice (small enough to browse on GitHub)
# ------------------------------------------------------------------------------
sample_ids = set(fact_out["order_id"].sample(1200, random_state=SEED))
sample = fact_out[fact_out.order_id.isin(sample_ids)].sort_values("order_date")
sample.to_csv(os.path.join(SAMP, "sample_fact_sales.csv"), index=False)
dim_customer_out.sample(400, random_state=SEED).to_csv(os.path.join(SAMP, "sample_customers.csv"), index=False)
dim_product_out.sample(80, random_state=SEED).to_csv(os.path.join(SAMP, "sample_products.csv"), index=False)

# ------------------------------------------------------------------------------
# Profile
# ------------------------------------------------------------------------------
rev = float(fact_out["realized_sales"].sum())
gp = float(fact_out["gross_profit"].sum())
profile = {
    "orders": int(fact_out.order_id.nunique()),
    "lines": int(len(fact_out)),
    "customers": int(dim_customer_out.customer_id.nunique()),
    "buying_customers": int(fact_out[fact_out.realized_sales > 0].customer_id.nunique()),
    "products": int(len(dim_product_out)),
    "revenue": round(rev, 2),
    "gross_profit": round(gp, 2),
    "margin_pct": round(gp / rev * 100, 2),
    "aov": round(rev / fact_out[fact_out.realized_sales > 0].order_id.nunique(), 2),
    "date_min": str(fact_out.order_date.min()),
    "date_max": str(fact_out.order_date.max()),
}
profile["revenue_by_year"] = (
    fact_out.assign(year=pd.to_datetime(fact_out.order_date).dt.year)
    .groupby("year")["realized_sales"].sum().round(0).to_dict()
)
print(json.dumps(profile, indent=2, default=str))
with open(os.path.join(ROOT, "scripts", "_data_profile.json"), "w", encoding="utf-8") as fh:
    json.dump(profile, fh, indent=2)
