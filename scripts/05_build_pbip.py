"""
05_build_pbip.py
Build a Power BI Project (PBIP) for NorthPeak Commerce from the cleaned star schema.

The project is stored as text (TMDL semantic model + PBIR report definition) so it
diffs in git, and it opens directly in Power BI Desktop:

    powerbi/NorthPeak/NorthPeak.pbip   ->  File > Open in Power BI Desktop

What it generates
-----------------
NorthPeak.SemanticModel   FactSales, DimCustomer, DimProduct, DimDate, DimRegion,
                          FactMarketingSpend, CustomerRFM, ProfitBridge, _Measures
                          (54 DAX measures, 6 relationships, 1 RLS role)
NorthPeak.Report          5 pages: Executive Overview, Sales Performance,
                          Customer Analytics, Profitability, Regional Performance

Usage:  python scripts/05_build_pbip.py
"""

import json
import os
import uuid

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "powerbi", "NorthPeak")
DATA_FOLDER = os.path.join(ROOT, "data", "processed").replace("\\", "/") + "/"
SM = os.path.join(OUT, "NorthPeak.SemanticModel")
RP = os.path.join(OUT, "NorthPeak.Report")


def uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "northpeak/" + seed))


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def dump(path: str, obj) -> None:
    write(path, json.dumps(obj, indent=2) + "\n")


# ---------------------------------------------------------------------------
# 1. TMDL: tables
# ---------------------------------------------------------------------------
PQ = {
    "string": "type text",
    "int64": "Int64.Type",
    "double": "type number",
    "decimal": "type number",
    "dateTime": "type date",
    "boolean": "type logical",
}


# Currency is written WITHOUT a scaling suffix. Power BI applies scaling in two
# places: trailing commas in a format string, and the visual's Display units. With
# Display units left on Auto (the default) both run, and the earlier
# '$#,##0.00,,M' printed '$23.69,,MM' on the KPI cards and '$77,61,264.34,,M' in
# the tables. Microsoft documents scaling commas as valid only when Display units
# is Custom or None, so the visual scales and the model format only styles:
# cards and axes read '$23.69M', tables keep the exact cents.
MONEY = '$#,0.00'


def column(name, dtype, source=None, *, hidden=False, fmt=None, summarize="none",
           calc=None, key=False, sort_by=None, time=False):
    out = [f"\tcolumn {name}" + (f" = {calc}" if calc else "")]
    out.append(f"\t\tdataType: {dtype}")
    if key:
        out.append("\t\tisKey")
    if time:
        out.append("\t\tdataCategory: Time")
    if hidden:
        out.append("\t\tisHidden")
    if fmt:
        out.append(f"\t\tformatString: {fmt}")
    out.append(f"\t\tlineageTag: {uid('col/' + name + (calc or ''))}")
    if summarize != "none":
        out.append(f"\t\tsummarizeBy: {summarize}")
    if source:
        out.append(f"\t\tsourceColumn: {source}")
    if sort_by:
        out.append(f"\t\tsortByColumn: {sort_by}")
    return "\n".join(out)


def measure(name, expr, fmt=MONEY, folder="01 Base"):
    # TMDL rejects an unescaped quote inside a property value ("InvalidValueFormat"),
    # and the format engine rejects a bare scaling suffix, so currency formats stay
    # plain: no quotes, no backslashes, no trailing commas.
    assert '"' not in fmt, f"format string must not contain a quote: {fmt}"
    assert "\\" not in fmt, f"format string must not contain a backslash: {fmt}"
    assert fmt[-1] not in ",M", f"format must not end in a scaling suffix: {fmt}"
    return (
        f"\tmeasure '{name}' = {expr}\n"
        f"\t\tformatString: {fmt}\n"
        f"\t\tlineageTag: {uid('measure/' + name)}\n"
        f"\t\tdisplayFolder: {folder}"
    )


def partition(table, file, types, extra_steps=""):
    cols = ", ".join('{"%s", %s}' % (c, PQ[t]) for c, t in types)
    return (
        f"\tpartition {table} = m\n"
        f"\t\tmode: import\n"
        f"\t\tsource =\n"
        f"\t\t\t\tlet\n"
        f'\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "{file}"), '
        f'[Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),\n'
        f"\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),\n"
        f"\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {{{cols}}})"
        f"{extra_steps}\n"
        f"\t\t\t\tin\n"
        f"\t\t\t\t    Typed\n"
    )


PLACEHOLDER_PART = (
    "\tpartition _Measures = m\n"
    "\t\tmode: import\n"
    "\t\tsource =\n"
    "\t\t\t\tlet\n"
    "\t\t\t\t    Source = #table(type table [Placeholder = text], {})\n"
    "\t\t\t\tin\n"
    "\t\t\t\t    Source\n"
)


def table(name, cols, part, measures="", time=False):
    body = "\n\n".join(c.strip("\n") for c in cols)
    head = f"table {name}\n\tlineageTag: {uid('table/' + name)}\n"
    if time:
        head += "\tdataCategory: Time\n"
    text = f"{head}\n{body}\n" if body else f"{head}\n"
    if measures:
        text += "\n" + "\n\n".join(m.strip("\n") for m in measures) + "\n"
    text += "\n" + part
    text += "\n\tannotation PBI_ResultType = Table\n"
    return text


# ---- FactSales -------------------------------------------------------------
fact_cols = [
    column("order_id", "string", "order_id"),
    column("date_key", "int64", "date_key", hidden=True),
    column("order_date", "dateTime", "order_date"),
    column("customer_id", "string", "customer_id", hidden=True),
    column("product_id", "string", "product_id", hidden=True),
    column("region_id", "string", "region_id", hidden=True),
    column("quantity", "int64", "quantity", fmt="#,0", summarize="sum"),
    column("unit_price", "double", "unit_price", fmt='$#,0.00'),
    column("discount_pct", "double", "discount_pct", fmt="0.0%"),
    column("gross_sales", "double", "gross_sales", fmt='$#,0.00', summarize="sum"),
    column("discount_amount", "double", "discount_amount", fmt='$#,0.00', summarize="sum"),
    column("net_sales", "double", "net_sales", fmt='$#,0.00', summarize="sum"),
    column("realized_sales", "double", "realized_sales", fmt='$#,0.00', summarize="sum"),
    column("cogs", "double", "cogs", fmt='$#,0.00', summarize="sum"),
    column("shipping_cost", "double", "shipping_cost", fmt='$#,0.00', summarize="sum"),
    column("reverse_logistics_cost", "double", "reverse_logistics_cost", fmt='$#,0.00', summarize="sum"),
    column("gross_profit", "double", "gross_profit", fmt='$#,0.00', summarize="sum"),
    column("order_status", "string", "order_status"),
    column("channel", "string", "channel"),
    column("payment_method", "string", "payment_method"),
    column("promo_code", "string", "promo_code"),
    column("is_realized", "boolean", "is_realized"),
    column("is_returned", "boolean", "is_returned"),
    column(
        "'Discount Band'",
        "string",
        calc='SWITCH ( TRUE (), [discount_pct] < 0.05, "0-5%", [discount_pct] < 0.15, "5-15%", '
             '[discount_pct] < 0.25, "15-25%", [discount_pct] < 0.30, "25-30%", '
             '[discount_pct] < 0.40, "30-40%", "40%+" )',
        # Without a numeric sort key the band axis sorts as text: 0-5%, 15-25%, 40%+, 5-15%.
        sort_by="'Discount Band Order'",
    ),
    column(
        "'Discount Band Order'",
        "int64",
        hidden=True,
        fmt="0",
        calc='SWITCH ( TRUE (), [discount_pct] < 0.05, 1, [discount_pct] < 0.15, 2, '
             '[discount_pct] < 0.25, 3, [discount_pct] < 0.30, 4, [discount_pct] < 0.40, 5, 6 )',
    ),
]
fact_types = [
    ("order_id", "string"), ("date_key", "int64"), ("order_date", "dateTime"),
    ("customer_id", "string"), ("product_id", "string"), ("region_id", "string"),
    ("quantity", "int64"), ("unit_price", "double"), ("discount_pct", "double"),
    ("gross_sales", "double"), ("discount_amount", "double"), ("net_sales", "double"),
    ("realized_sales", "double"), ("cogs", "double"), ("shipping_cost", "double"),
    ("reverse_logistics_cost", "double"), ("gross_profit", "double"),
    ("order_status", "string"), ("channel", "string"), ("payment_method", "string"),
    ("promo_code", "string"), ("is_realized", "boolean"), ("is_returned", "boolean"),
]

# ---- dimensions ------------------------------------------------------------
cust_cols = [
    column("customer_id", "string", "customer_id", key=True),
    column("first_name", "string", "first_name"),
    column("last_name", "string", "last_name"),
    column("email", "string", "email"),
    column("signup_date", "dateTime", "signup_date"),
    column("country", "string", "country"),
    column("region", "string", "region"),
    column("segment", "string", "segment"),
    column("acquisition_channel", "string", "acquisition_channel"),
    column("is_unknown_member", "boolean", "is_unknown_member"),
]
cust_types = [(c, t) for c, t in zip(
    ["customer_id", "first_name", "last_name", "email", "signup_date", "country",
     "region", "segment", "acquisition_channel", "is_unknown_member"],
    ["string", "string", "string", "string", "dateTime", "string", "string", "string", "string", "boolean"])]

prod_cols = [
    column("product_id", "string", "product_id", key=True),
    column("sku", "string", "sku"),
    column("product_name", "string", "product_name"),
    column("category", "string", "category"),
    column("subcategory", "string", "subcategory"),
    column("list_price", "double", "list_price", fmt='$#,0.00'),
    column("unit_cost", "double", "unit_cost", fmt='$#,0.00'),
    column("launch_date", "dateTime", "launch_date"),
    column("supplier", "string", "supplier"),
    column("unit_margin", "double", "unit_margin", fmt='$#,0.00'),
    column("list_margin_pct", "double", "list_margin_pct", fmt="0.0%"),
    column("is_missing_cost", "boolean", "is_missing_cost"),
]
prod_types = [(c, t) for c, t in zip(
    ["product_id", "sku", "product_name", "category", "subcategory", "list_price",
     "unit_cost", "launch_date", "supplier", "unit_margin", "list_margin_pct", "is_missing_cost"],
    ["string"] * 5 + ["double", "double", "dateTime", "string", "double", "double", "boolean"])]

date_cols = [
    column("date_key", "int64", "date_key", key=True, fmt="0"),
    column("date", "dateTime", "date", fmt="dd/mm/yyyy", time=True),
    column("year", "int64", "year", fmt="0"),
    column("quarter", "string", "quarter"),
    column("month", "int64", "month", hidden=True),
    column("month_name", "string", "month_name", sort_by="month"),
    column("year_month", "string", "year_month"),
    column("iso_week", "int64", "iso_week", fmt="0"),
    column("day_of_week", "int64", "day_of_week", hidden=True),
    column("day_name", "string", "day_name", sort_by="day_of_week"),
    column("is_weekend", "boolean", "is_weekend"),
    column("is_promo_period", "boolean", "is_promo_period"),
    column("fiscal_year", "int64", "fiscal_year", fmt="0"),
]
date_types = [(c, t) for c, t in zip(
    ["date_key", "date", "year", "quarter", "month", "month_name", "year_month",
     "iso_week", "day_of_week", "day_name", "is_weekend", "is_promo_period", "fiscal_year"],
    ["int64", "dateTime", "int64", "string", "int64", "string", "string",
     "int64", "int64", "string", "boolean", "boolean", "int64"])]

region_cols = [
    column("region_id", "string", "region_id", key=True),
    column("country", "string", "country"),
    column("region", "string", "region"),
]
region_types = [("region_id", "string"), ("country", "string"), ("region", "string")]

mkt_cols = [
    column("month_key", "int64", "month_key", hidden=True, fmt="0"),
    column("region", "string", "region"),
    column("channel", "string", "channel"),
    column("spend", "double", "spend", fmt='$#,0.00', summarize="sum"),
    column("month_start", "dateTime", "month_start", hidden=True),
]
mkt_types = [("month_key", "int64"), ("region", "string"), ("channel", "string"),
             ("spend", "double")]
mkt_extra = (
    ',\n\t\t\t\t    WithMonth = Table.AddColumn(Typed, "month_start", '
    'each Date.FromText([month] & "-01"), type date)'
)
# month_start is created by the query, so it must not be type-converted from the CSV
mkt_types = [t for t in mkt_types if t[0] != "month_start"]
mkt_type_list = ", ".join('{"%s", %s}' % (c, PQ[t]) for c, t in mkt_types)
mkt_part = (
    "\tpartition FactMarketingSpend = m\n"
    "\t\tmode: import\n"
    "\t\tsource =\n"
    "\t\t\t\tlet\n"
    '\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "fact_marketing_spend.csv"), '
    '[Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),\n'
    "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),\n"
    "\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {" + mkt_type_list + "}),\n"
    '\t\t\t\t    WithMonth = Table.AddColumn(Typed, "month_start", each #date('
    'Number.RoundDown([month_key] / 100), Number.Mod([month_key], 100), 1), type date)\n'
    "\t\t\t\tin\n"
    "\t\t\t\t    WithMonth\n"
)

rfm_cols = [
    column("customer_id", "string", "customer_id", key=True),
    column("recency_days", "int64", "recency_days", fmt="#,0"),
    column("frequency", "int64", "frequency", fmt="#,0"),
    column("monetary", "double", "monetary", fmt='$#,0'),
    column("gross_profit", "double", "gross_profit", fmt='$#,0'),
    column("first_order_date", "dateTime", "first_order_date"),
    column("last_order_date", "dateTime", "last_order_date"),
    column("r_score", "int64", "r_score", fmt="0"),
    column("f_score", "int64", "f_score", fmt="0"),
    column("m_score", "int64", "m_score", fmt="0"),
    column("rfm_cell", "string", "rfm_cell"),
    column("rfm_segment", "string", "rfm_segment"),
]
rfm_types = [("customer_id", "string"), ("recency_days", "int64"), ("frequency", "int64"),
             ("monetary", "double"), ("gross_profit", "double"),
             ("first_order_date", "dateTime"), ("last_order_date", "dateTime"),
             ("r_score", "int64"), ("f_score", "int64"), ("m_score", "int64"),
             ("rfm_cell", "string"), ("rfm_segment", "string")]

bridge_cols = [
    column("stage_order", "int64", "stage_order", hidden=True, fmt="0"),
    column("stage", "string", "stage", sort_by="stage_order"),
    column("amount", "double", "amount", fmt=MONEY, summarize="sum"),
]
bridge_types = [("stage_order", "int64"), ("stage", "string"), ("amount", "double")]

TABLES = {
    "FactSales": table("FactSales", fact_cols, partition("FactSales", "fact_sales.csv", fact_types)),
    "DimCustomer": table("DimCustomer", cust_cols, partition("DimCustomer", "dim_customer.csv", cust_types)),
    "DimProduct": table("DimProduct", prod_cols, partition("DimProduct", "dim_product.csv", prod_types)),
    "DimDate": table("DimDate", date_cols, partition("DimDate", "dim_date.csv", date_types), time=True),
    "DimRegion": table("DimRegion", region_cols, partition("DimRegion", "dim_region.csv", region_types)),
    "FactMarketingSpend": table("FactMarketingSpend", mkt_cols, mkt_part),
    "CustomerRFM": table("CustomerRFM", rfm_cols, partition("CustomerRFM", "dim_customer_rfm.csv", rfm_types)),
    "ProfitBridge": table("ProfitBridge", bridge_cols, partition("ProfitBridge", "dim_profit_bridge.csv", bridge_types)),
}

# ---------------------------------------------------------------------------
# 2. TMDL: measures
# ---------------------------------------------------------------------------
MEASURES = [
    # 01 Base
    ("Gross Sales", "SUM ( FactSales[gross_sales] )", MONEY, "01 Base"),
    ("Discount Amount", "SUM ( FactSales[discount_amount] )", MONEY, "01 Base"),
    ("Discount Rate %", "DIVIDE ( [Discount Amount], [Gross Sales] )", "0.0%", "01 Base"),
    ("Net Sales", "SUM ( FactSales[net_sales] )", MONEY, "01 Base"),
    ("Total Sales", "SUM ( FactSales[realized_sales] )", MONEY, "01 Base"),
    # Orders must sit on the same realised base as revenue, otherwise AOV is computed
    # as realised revenue divided by cancelled-and-returned orders too: 35,096 orders
    # in FY2025 instead of the 33,023 the KPI glossary publishes, and $273 AOV instead
    # of $290. The dashboard and the written analysis have to return one number.
    ("Total Orders",
     "CALCULATE ( DISTINCTCOUNT ( FactSales[order_id] ), FactSales[is_realized] = TRUE )",
     "#,0", "01 Base"),
    ("Total Units", "SUM ( FactSales[quantity] )", "#,0", "01 Base"),
    ("Order Lines", "COUNTROWS ( FactSales )", "#,0", "01 Base"),
    ("Average Order Value", "DIVIDE ( [Total Sales], [Total Orders] )", '$#,0.00', "01 Base"),
    ("Average Selling Price", "DIVIDE ( [Total Sales], [Total Units] )", '$#,0.00', "01 Base"),
    ("Lines per Order",
     "DIVIDE ( CALCULATE ( COUNTROWS ( FactSales ), FactSales[is_realized] = TRUE ), [Total Orders] )",
     "0.00", "01 Base"),

    # 02 Profit
    ("COGS", "SUM ( FactSales[cogs] )", MONEY, "02 Profit"),
    ("Shipping Cost", "SUM ( FactSales[shipping_cost] )", MONEY, "02 Profit"),
    ("Reverse Logistics", "SUM ( FactSales[reverse_logistics_cost] )", MONEY, "02 Profit"),
    ("Gross Profit", "SUM ( FactSales[gross_profit] )", MONEY, "02 Profit"),
    ("Profit Margin %", "DIVIDE ( [Gross Profit], [Total Sales] )", "0.0%", "02 Profit"),
    ("Profit per Order", "DIVIDE ( [Gross Profit], [Total Orders] )", '$#,0.00', "02 Profit"),
    ("Fulfillment Cost %", "DIVIDE ( [Shipping Cost] + [Reverse Logistics], [Total Sales] )", "0.0%", "02 Profit"),
    ("Loss-making Lines", "CALCULATE ( COUNTROWS ( FactSales ), FactSales[gross_profit] < 0 )", "#,0", "02 Profit"),
    ("Loss-making Line %", "DIVIDE ( [Loss-making Lines], [Order Lines] )", "0.0%", "02 Profit"),
    ("Returned Lines", "CALCULATE ( COUNTROWS ( FactSales ), FactSales[is_returned] = TRUE )", "#,0", "02 Profit"),
    ("Return Rate %", "DIVIDE ( [Returned Lines], [Order Lines] )", "0.0%", "02 Profit"),
    ("Returned Value", "CALCULATE ( SUM ( FactSales[net_sales] ), FactSales[is_returned] = TRUE )", MONEY, "02 Profit"),

    # 03 Time
    ("Sales YTD", "TOTALYTD ( [Total Sales], DimDate[date] )", MONEY, "03 Time"),
    ("Sales MTD", "TOTALMTD ( [Total Sales], DimDate[date] )", MONEY, "03 Time"),
    ("Sales LY", "CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( DimDate[date] ) )", MONEY, "03 Time"),
    ("Sales LM", "CALCULATE ( [Total Sales], PREVIOUSMONTH ( DimDate[date] ) )", MONEY, "03 Time"),
    ("Sales MoM %", "DIVIDE ( [Total Sales] - [Sales LM], [Sales LM] )", "0.0%", "03 Time"),
    ("Sales YoY %", "DIVIDE ( [Total Sales] - [Sales LY], [Sales LY] )", "0.0%", "03 Time"),
    ("Sales Rolling 3M",
     "CALCULATE ( [Total Sales], DATESINPERIOD ( DimDate[date], MAX ( DimDate[date] ), -3, MONTH ) )",
     MONEY, "03 Time"),
    ("Margin pts vs LY",
     "VAR Cur = [Profit Margin %] VAR Pri = CALCULATE ( [Profit Margin %], SAMEPERIODLASTYEAR ( DimDate[date] ) ) "
     "RETURN ( Cur - Pri ) * 100",
     "0.0", "03 Time"),

    # 04 Customer
    # Docs define Active Customers as customers with at least one *realised* order.
    # Counting every line also counted fully returned orders and CUST-UNKNOWN, which
    # overstated the base (39,942) and understated revenue per customer and repeat rate.
    ("Active Customers",
     "CALCULATE ( DISTINCTCOUNT ( FactSales[customer_id] ), FactSales[is_realized] = TRUE )",
     "#,0", "04 Customer"),
    ("Revenue per Customer", "DIVIDE ( [Total Sales], [Active Customers] )", '$#,0.00', "04 Customer"),
    ("Orders per Customer", "DIVIDE ( [Total Orders], [Active Customers] )", "0.00", "04 Customer"),
    # The numerator must use the same realised base as [Active Customers], otherwise a
    # customer whose second order was fully returned counts as a repeat buyer.
    ("Repeat Purchase Rate %",
     "VAR Multi = CALCULATE ( DISTINCTCOUNT ( FactSales[customer_id] ), "
     "FILTER ( VALUES ( FactSales[customer_id] ), "
     "CALCULATE ( DISTINCTCOUNT ( FactSales[order_id] ), FactSales[is_realized] = TRUE ) >= 2 ) ) "
     "RETURN DIVIDE ( Multi, [Active Customers] )",
     "0.0%", "04 Customer"),
    # Rewritten after Desktop left the card empty on the old CALCULATETABLE/INTERSECT
    # version: same result, built only from constructs used elsewhere in the model.
    ("Customer Retention %",
     "VAR Cur = MAX ( DimDate[year] ) "
     "VAR Pri = Cur - 1 "
     "VAR PriorCust = CALCULATETABLE ( VALUES ( FactSales[customer_id] ), "
     "REMOVEFILTERS ( DimDate ), DimDate[year] = Pri, FactSales[is_realized] = TRUE ) "
     "VAR Retained = FILTER ( PriorCust, CALCULATE ( COUNTROWS ( FactSales ), "
     "REMOVEFILTERS ( DimDate ), DimDate[year] = Cur, FactSales[is_realized] = TRUE ) > 0 ) "
     "RETURN DIVIDE ( COUNTROWS ( Retained ), COUNTROWS ( PriorCust ) )",
     "0.0%", "04 Customer"),
    # The previous definition was [Total Sales] / distinct customers over all dates,
    # which is [Revenue per Customer] restated: both cards printed $610.58 side by
    # side. Lifetime value has to measure profit over a stated horizon, not revenue
    # over all time, so this is gross profit per buying customer across 24 months.
    # The horizon is in the name of the card so the number cannot be misread as
    # "what this customer will spend eventually".
    ("Customer Lifetime Value",
     "VAR AsOf = MAX ( DimDate[date] ) "
     "VAR Window = DATESINPERIOD ( DimDate[date], AsOf, -24, MONTH ) "
     "VAR WindowProfit = CALCULATE ( [Gross Profit], Window ) "
     "VAR WindowBuyers = CALCULATE ( DISTINCTCOUNT ( FactSales[customer_id] ), Window, "
     "FactSales[is_realized] = TRUE ) "
     "RETURN DIVIDE ( WindowProfit, WindowBuyers )",
     '$#,0.00', "04 Customer"),

    # 05 RFM
    ("Customers", "COUNTROWS ( CustomerRFM )", "#,0", "05 RFM"),
    ("RFM Revenue", "SUM ( CustomerRFM[monetary] )", MONEY, "05 RFM"),
    ("Champions", "CALCULATE ( COUNTROWS ( CustomerRFM ), CustomerRFM[rfm_segment] = \"Champions\" )", "#,0", "05 RFM"),
    # Segment-context measure: without REMOVEFILTERS it collapses to one total and
    # repeats the same number on every table row.
    ("Revenue Share %",
     "DIVIDE ( [RFM Revenue], CALCULATE ( [RFM Revenue], REMOVEFILTERS ( CustomerRFM[rfm_segment] ) ) )",
     "0.0%", "05 RFM"),
    ("At Risk Revenue",
     "CALCULATE ( SUM ( CustomerRFM[monetary] ), "
     "CustomerRFM[rfm_segment] IN { \"At Risk\", \"Cannot Lose Them\" } )",
     MONEY, "05 RFM"),

    # 06 Commercial
    ("Marketplace Sales", "CALCULATE ( [Total Sales], FactSales[channel] = \"Marketplace\" )", MONEY, "06 Commercial"),
    ("Marketplace Margin %", "CALCULATE ( [Profit Margin %], FactSales[channel] = \"Marketplace\" )", "0.0%", "06 Commercial"),
    ("Marketplace Share %", "DIVIDE ( [Marketplace Sales], [Total Sales] )", "0.0%", "06 Commercial"),
    ("Media Spend", "SUM ( FactMarketingSpend[spend] )", MONEY, "06 Commercial"),
    ("Marketplace ROAS",
     "DIVIDE ( [Marketplace Sales], CALCULATE ( [Media Spend], FactMarketingSpend[channel] = \"Marketplace\" ) )",
     "0.00", "06 Commercial"),
    ("Revenue North America", "CALCULATE ( [Total Sales], DimRegion[region] = \"North America\" )", MONEY, "06 Commercial"),
    ("Revenue Europe", "CALCULATE ( [Total Sales], DimRegion[region] = \"Europe\" )", MONEY, "06 Commercial"),
    ("Revenue APAC", "CALCULATE ( [Total Sales], DimRegion[region] = \"APAC\" )", MONEY, "06 Commercial"),
    ("Revenue LATAM", "CALCULATE ( [Total Sales], DimRegion[region] = \"LATAM\" )", MONEY, "06 Commercial"),
    ("Revenue MEA", "CALCULATE ( [Total Sales], DimRegion[region] = \"MEA\" )", MONEY, "06 Commercial"),
    ("Region Rank", "RANKX ( ALL ( DimRegion[region] ), [Total Sales],, DESC )", "#,0", "06 Commercial"),
    ("Bridge Amount", "SUM ( ProfitBridge[amount] )", MONEY, "06 Commercial"),
]
MEASURES_TMDL = [measure(*m) for m in MEASURES]
# re-attach display folders: measure() takes (name, expr, fmt, folder)
TABLES["_Measures"] = table("_Measures", [], PLACEHOLDER_PART, MEASURES_TMDL)

# ---------------------------------------------------------------------------
# 3. TMDL: database, model, relationships, roles
# ---------------------------------------------------------------------------
write(os.path.join(SM, "definition", "database.tmdl"),
      "database\n\tcompatibilityLevel: 1606\n")

write(os.path.join(SM, "definition", "expressions.tmdl"),
      'expression DataFolder = "%s" meta [IsParameterQuery = true, Type = "Text"]\n'
      "\tlineageTag: %s\n\n\tannotation PBI_ResultType = Text\n"
      % (DATA_FOLDER, uid("param/DataFolder")))

RELATIONSHIPS = [
    ("FactSales.customer_id", "DimCustomer.customer_id"),
    ("FactSales.product_id", "DimProduct.product_id"),
    ("FactSales.date_key", "DimDate.date_key"),
    ("FactSales.region_id", "DimRegion.region_id"),
    ("FactMarketingSpend.month_start", "DimDate.date"),
    ("CustomerRFM.customer_id", "DimCustomer.customer_id"),
]
rel_tmdl = "\n\n".join(
    f"relationship {uid('rel/' + a + b)}\n\tfromColumn: {a}\n\ttoColumn: {b}"
    for a, b in RELATIONSHIPS
) + "\n"

write(os.path.join(SM, "definition", "relationships.tmdl"), rel_tmdl)

ROLE = (
    "role 'Regional Manager'\n"
    "\tmodelPermission: read\n\n"
    "\ttablePermission DimRegion = [region] = \"North America\"\n\n"
    "\tannotation PBI_Id = " + uid("role/regional").replace("-", "") + "\n"
)
write(os.path.join(SM, "definition", "roles", "Regional Manager.tmdl"), ROLE)

tables_ref = "\n".join(f"ref table {t}" for t in TABLES)
model_tmdl = (
    "model Model\n"
    "\tculture: en-US\n"
    "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
    "\tsourceQueryCulture: en-US\n"
    "\tdataAccessOptions\n"
    "\t\tlegacyRedirects\n"
    "\t\treturnErrorValuesAsNull\n\n"
    'annotation PBI_QueryOrder = ["DataFolder","FactSales","DimCustomer","DimProduct",'
    '"DimDate","DimRegion","FactMarketingSpend","CustomerRFM","ProfitBridge","_Measures"]\n\n'
    "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
    'annotation PBI_ProTooling = ["DevMode"]\n\n'
    f"{tables_ref}\n\n"
    "ref role 'Regional Manager'\n"
)
write(os.path.join(SM, "definition", "model.tmdl"), model_tmdl)

for name, text in TABLES.items():
    write(os.path.join(SM, "definition", "tables", f"{name}.tmdl"), text)

dump(os.path.join(SM, ".platform"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "SemanticModel", "displayName": "NorthPeak"},
    "config": {"version": "2.0", "logicalId": uid("sm")},
})
dump(os.path.join(SM, "definition.pbism"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
    "version": "4.2",
    "settings": {},
})

# ---------------------------------------------------------------------------
# 4. Report: PBIR pages and visuals
# ---------------------------------------------------------------------------
def fld(entity, prop, kind="Column"):
    return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(entity, prop, kind="Column", active=False):
    d = {"field": fld(entity, prop, kind),
         "queryRef": f"{entity}.{prop}",
         "nativeQueryRef": prop}
    if active:
        d["active"] = True
    return d


VISUAL_SCHEMA = {
    "card": "1.0.0",
    "textbox": "2.15.0",
    "barChart": "2.15.0",
    "columnChart": "2.15.0",
    "lineChart": "2.15.0",
    "donutChart": "2.15.0",
    "tableEx": "2.15.0",
    "pivotTable": "2.15.0",
    "slicer": "2.15.0",
}


def visual(vtype, box, title, cat=(), vals=(), series=(), table_values=None, scope=""):
    # Scope the id by page: two pages can hold a visual with the same title, and a
    # duplicate container name across pages is not a valid report.
    vid = uid(f"{scope}/visual/" + title + vtype)
    x, y, w, h = box
    if vtype not in VISUAL_SCHEMA:
        raise ValueError(f"unsupported visual type {vtype}")
    qs = {}
    if vtype == "slicer":
        qs["Values"] = {"projections": [proj(cat[0][0], cat[0][1], active=True)]}
    elif cat:
        qs["Category"] = {"projections": [proj(e, p, active=(i == 0)) for i, (e, p) in enumerate(cat)]}
    if series:
        qs["Series"] = {"projections": [proj(e, p) for e, p in series]}
    if table_values:
        qs["Values"] = {"projections": [proj(e, p, kind=k) for e, p, k in table_values]}
    elif vals:
        qs["Values" if vtype == "card" else "Y"] = {
            "projections": [proj(e, p, kind="Measure") for e, p in vals]}
    query = {"queryState": qs}
    vco = {"title": [{"properties": {"text": lit(title), "fontSize": lit(12),
                                    "fontFamily": lit("Segoe UI Semibold"),
                                    "fontColor": csolid("#0B1F3A")}}]}

    # One 12px inset on every card, so titles, values and table headers all start on
    # the same inner line. Charts get the same inset through their plot area.
    pad_v = 8 if vtype == "tableEx" else 12
    pad_top = pad_v
    if vtype == "card":
        # The caption sits above the tile, so the tile needs less air on top.
        pad_top, pad_v = 4, 8
    vco["padding"] = [{"properties": {"top": lit(pad_top), "bottom": lit(pad_v),
                                      "left": lit(12), "right": lit(12)}}]
    vco["background"] = [{"properties": {"show": lit(True), "color": csolid("#FFFFFF"),
                                         "transparency": lit(0)}}]
    vco["border"] = [{"properties": {"show": lit(True), "color": csolid("#E2E8F0"),
                                     "radius": lit(8)}}]

    if vtype == "card":
        # The caption is drawn by the textbox above the tile, so switch the
        # container title off. Two labels would read as a duplicate.
        vco["title"] = [{"properties": {"show": lit(False)}}]

    obj = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/"
                   + VISUAL_SCHEMA[vtype] + "/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 0},
        "visual": {
            "visualType": vtype,
            "query": query,
            "drillFilterOtherVisuals": True,
            "visualContainerObjects": vco,
        },
    }

    if vtype == "card":
        # The value is centred in the tile by default, so the caption above it is
        # centred too, and the category label underneath is switched off.
        obj["visual"]["objects"] = {
            "categoryLabels": [{"properties": {"show": lit(False)}}],
            "labels": [{"properties": {"fontSize": lit(30), "fontFamily": lit("Segoe UI Semibold"),
                                       "color": csolid("#0B1F3A")}}],
        }

    # A legend that names the only series is noise. Keep it for donuts, where it is
    # the category key, and for charts that plot more than one measure.
    if vtype in ("barChart", "columnChart", "lineChart") and len(vals) <= 1 and not series:
        obj["visual"]["objects"] = {"legend": [{"properties": {"show": lit(False)}}]}

    # Rank bars by the value a reader is scanning for. Ordinal axes (year, quarter,
    # discount band, bridge stage) keep their own order.
    rankable = {"region", "category", "channel", "segment", "acquisition_channel", "rfm_segment"}
    if vtype in ("barChart", "columnChart") and vals and cat and cat[0][1] in rankable:
        query["sortDefinition"] = {"sort": [{"field": fld(vals[0][0], vals[0][1], "Measure"),
                                             "direction": "Descending"}], "isDefaultSort": True}
    elif vtype == "tableEx" and table_values:
        # Rank the table by the money column the reader scans first, not by the
        # count that happens to sit next to the category.
        measures = [(e, p) for e, p, k in table_values if k == "Measure"]
        first_measure = next((m for m in measures if m[1] == "Total Sales"), None)             or next((m for m in measures if "Revenue" in m[1]), None)             or (measures[0] if measures else None)
        if first_measure:
            query["sortDefinition"] = {"sort": [{"field": fld(first_measure[0], first_measure[1], "Measure"),
                                                 "direction": "Descending"}], "isDefaultSort": True}
    if vtype == "slicer":
        # Power BI does not draw the container title on a slicer, so the label has
        # to come from the slicer header. Without it the card shows a bare "All".
        obj["visual"]["objects"] = {
            "data": [{"properties": {"mode": lit("Dropdown")}}],
            "header": [{"properties": {"show": lit(True), "text": lit(title),
                                       "textSize": lit(10), "fontColor": csolid("#475569")}}],
            "items": [{"properties": {"textSize": lit(10), "fontColor": csolid("#0B1F3A")}}],
            "selection": [{"properties": {"singleSelect": lit(False)}}],
        }
        obj["visual"]["visualContainerObjects"] = {
            "title": [{"properties": {"show": lit(False)}}],
            "padding": [{"properties": {"top": lit(10), "bottom": lit(8),
                                        "left": lit(12), "right": lit(12)}}],
            "background": [{"properties": {"show": lit(True), "color": csolid("#FFFFFF"),
                                           "transparency": lit(0)}}],
            "border": [{"properties": {"show": lit(True), "color": csolid("#E2E8F0"),
                                       "radius": lit(8)}}],
        }
        # One group per field, so a choice made on page 1 still holds on page 5.
        obj["visual"]["syncGroup"] = {
            "groupName": f"sync/{cat[0][0]}/{cat[0][1]}",
            "fieldChanges": True,
            "filterChanges": True,
        }
    return vid, obj


M = lambda p: ("_Measures", p)  # noqa: E731

# ---------------------------------------------------------------------------
# 4b. Design system
#     One grid for all five pages plus the typography settings the theme applies.
#     Page is 1600 wide with a 40px margin and 16px gutters; the KPI row and the
#     chart rows snap to the same column edges on every page.
# ---------------------------------------------------------------------------
PAGE_W, PAGE_H = 1600, 1036
PAD = 40                       # page margin
GUT = 16                       # gutter between visual containers
FULL_W = PAGE_W - 2 * PAD      # 1520
LEFT_W = 920                   # left column of a split row
RIGHT_W = FULL_W - LEFT_W - GUT  # 584
RIGHT_X = PAD + LEFT_W + GUT   # 976
CARD_W = (FULL_W - 4 * GUT) / 5
HDR_Y, HDR_H = 6, 62
FILT_Y, FILT_H = 76, 76      # one filter bar, in the same place on every page
KPI_Y, KPI_H = 160, 84
R1_Y, R1_H = 252, 228        # charts read better slightly wider than tall
R2_Y = 488                   # second band, shared by all pages

# Every band is separated by GAP_PX and the last band on a page ends on BOTTOM,
# so the five pages share one vertical rhythm. The build checks this.
GAP_PX = 8
BOTTOM = 1020

# The four filters a commercial reader needs on every page. Year and region set
# the context; category and channel drive the comparison.
FILTER_FIELDS = [("Year", "DimDate", "year"),
                 ("Region", "DimRegion", "region"),
                 ("Category", "DimProduct", "category"),
                 ("Channel", "FactSales", "channel")]
SLICER_W = (FULL_W - 4 * GUT) / 5   # same width as a KPI card


def slicers():
    """The filter bar: four dropdown slicers, synced across all five pages."""
    return [("slicer", (PAD + i * (SLICER_W + GUT), FILT_Y, SLICER_W, FILT_H), label,
             [(entity, prop)])
            for i, (label, entity, prop) in enumerate(FILTER_FIELDS)]


# A KPI tile is a caption plus a number. Desktop does not draw a container title
# on a card visual, so the caption is its own small text object above the tile,
# where it always renders.
CAPTION_H = 24


def cards(specs):
    """Five KPI tiles across the top, on the shared column grid."""
    out = []
    for i, (label, measure) in enumerate(specs):
        x = PAD + i * (CARD_W + GUT)
        out.append(("caption", (x, KPI_Y, CARD_W, CAPTION_H), label))
        out.append(("card", (x, KPI_Y + CAPTION_H, CARD_W, KPI_H - CAPTION_H),
                    label, [], [M(measure)]))
    return out


def lit(value):
    """PBIR literal: numbers carry a D suffix, booleans are lowercase text."""
    if isinstance(value, bool):
        return {"expr": {"Literal": {"Value": "true" if value else "false"}}}
    if isinstance(value, (int, float)):
        return {"expr": {"Literal": {"Value": f"{value}D"}}}
    return {"expr": {"Literal": {"Value": f"'{value}'"}}}


def solid(color):
    return {"solid": {"color": color}}


def csolid(color):
    """Colour for a visual object, where the value must live in an expression."""
    return {"solid": {"color": {"expr": {"Literal": {"Value": f"'{color}'"}}}}}


def para(text, size, color, *, bold=False, align="left"):
    style = {"fontFamily": "Segoe UI Semibold" if bold else "Segoe UI",
             "fontSize": size, "color": color}
    if bold:
        style["fontWeight"] = "600"
    return {"textRuns": [{"value": text, "textStyle": style}],
            "horizontalTextAlignment": align}


# A textbox is a container without a query, so the card frame from the theme is
# switched off on the textbox itself.
NO_FRAME = {
    "background": [{"properties": {"show": lit(False)}}],
    "border": [{"properties": {"show": lit(False)}}],
    "title": [{"properties": {"show": lit(False)}}],
    "padding": [{"properties": {"top": lit(0), "bottom": lit(0),
                                "left": lit(0), "right": lit(0)}}],
}


def textbox(box, paragraphs, scope, name):
    vid = uid(f"{scope}/textbox/{name}")
    x, y, w, h = box
    return vid, {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
                   "visualContainer/2.15.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 0},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
            "visualContainerObjects": NO_FRAME,
        },
    }


def page_header(title, subtitle):
    """Page title and a one-line business framing, plus the report scope note."""
    return [
        textbox((PAD, HDR_Y, 920, HDR_H),
                [para(title, "20pt", "#0B1F3A", bold=True),
                 para(subtitle, "10.5pt", "#64748B")], title, "heading"),
        # The scope note sits at the right edge of the filter bar, so the filters
        # and the period they act on read as one line.
        textbox((PAD + 4 * (CARD_W + GUT), FILT_Y + 16, CARD_W, 44),
                [para("NorthPeak Commerce", "10pt", "#475569", align="right"),
                 para("FY2023 \u2013 FY2025  \u00b7  All figures in USD", "10pt", "#64748B",
                      align="right")], title, "scope"),
    ]

PAGES = [
    ("Executive Overview",
     "Revenue, margin and customer base, three years \u00b7 Unmapped = 39 lines, 0.02% of revenue",
     cards([("Net Revenue (3 yr)", "Total Sales"),
            ("Gross Profit", "Gross Profit"),
            ("Orders", "Total Orders"),
            ("Active Customers", "Active Customers"),
            ("Revenue per Customer", "Revenue per Customer")]) + [
        ("lineChart", (PAD, R1_Y, LEFT_W, R1_H), "Net revenue by month",
         [("DimDate", "year_month")], [M("Total Sales")]),
        ("donutChart", (RIGHT_X, R1_Y, RIGHT_W, R1_H), "Revenue by category",
         [("DimProduct", "category")], [M("Total Sales")]),
        ("barChart", (PAD, R2_Y, LEFT_W, 222), "Revenue by region",
         [("DimRegion", "region")], [M("Total Sales")]),
        ("columnChart", (RIGHT_X, R2_Y, RIGHT_W, 222), "Revenue vs profit by year",
         [("DimDate", "year")], [M("Total Sales"), M("Gross Profit")]),
        ("tableEx", (PAD, R2_Y + 222 + GAP_PX, FULL_W, BOTTOM - (R2_Y + 222 + GAP_PX)), "RFM segments",
         [], [], (), [("CustomerRFM", "rfm_segment", "Column"), M("Customers") + ("Measure",),
                      M("RFM Revenue") + ("Measure",), M("Revenue Share %") + ("Measure",)]),
    ]),
    ("Sales Performance",
     "Order volume, pricing and discount effectiveness",
     cards([("Net Revenue", "Total Sales"),
            ("Orders", "Total Orders"),
            ("Average Order Value", "Average Order Value"),
            ("Discount Rate", "Discount Rate %"),
            ("Units Sold", "Total Units")]) + [
        ("lineChart", (PAD, R1_Y, LEFT_W, R1_H), "Monthly revenue and 3-month moving average",
         [("DimDate", "year_month")], [M("Total Sales"), M("Sales Rolling 3M")]),
        ("columnChart", (RIGHT_X, R1_Y, RIGHT_W, R1_H), "Revenue by quarter",
         [("DimDate", "quarter")], [M("Total Sales")]),
        ("columnChart", (PAD, R2_Y, LEFT_W, 228), "Revenue and profit by category",
         [("DimProduct", "category")], [M("Total Sales"), M("Gross Profit")]),
        ("columnChart", (RIGHT_X, R2_Y, RIGHT_W, 228), "Margin by discount band",
         [("FactSales", "Discount Band")], [M("Profit Margin %")]),
        ("tableEx", (PAD, R2_Y + 228 + GAP_PX, FULL_W, BOTTOM - (R2_Y + 228 + GAP_PX)), "Category performance",
         [], [], (), [("DimProduct", "category", "Column"), M("Total Sales") + ("Measure",),
                      M("Gross Profit") + ("Measure",), M("Profit Margin %") + ("Measure",),
                      M("Discount Rate %") + ("Measure",)]),
    ]),
    ("Customer Analytics",
     "Retention, loyalty and RFM segmentation",
     cards([("Active Customers", "Active Customers"),
            ("Repeat Purchase Rate", "Repeat Purchase Rate %"),
            ("12-Month Retention", "Customer Retention %"),
            ("LTV (24-month GP)", "Customer Lifetime Value"),
            ("Revenue per Customer", "Revenue per Customer")]) + [
        ("lineChart", (PAD, R1_Y, LEFT_W, R1_H), "Monthly active customers",
         [("DimDate", "year_month")], [M("Active Customers")]),
        ("barChart", (RIGHT_X, R1_Y, RIGHT_W, R1_H), "Revenue by acquisition channel",
         [("DimCustomer", "acquisition_channel")], [M("Total Sales")]),
        ("tableEx", (PAD, R2_Y, LEFT_W, 296), "RFM segments",
         [], [], (), [("CustomerRFM", "rfm_segment", "Column"), M("Customers") + ("Measure",),
                      M("RFM Revenue") + ("Measure",), M("Revenue Share %") + ("Measure",)]),
        ("donutChart", (RIGHT_X, R2_Y, RIGHT_W, 296), "Revenue share by RFM segment",
         [("CustomerRFM", "rfm_segment")], [M("RFM Revenue")]),
        ("barChart", (PAD, R2_Y + 296 + GAP_PX, LEFT_W, BOTTOM - (R2_Y + 296 + GAP_PX)), "Revenue by customer segment",
         [("DimCustomer", "segment")], [M("Total Sales")]),
        ("barChart", (RIGHT_X, R2_Y + 296 + GAP_PX, RIGHT_W, BOTTOM - (R2_Y + 296 + GAP_PX)), "Customers by acquisition channel",
         [("DimCustomer", "acquisition_channel")], [M("Active Customers")]),
    ]),
    ("Profitability",
     "From gross sales to gross profit: cost and margin drivers",
     cards([("Gross Profit", "Gross Profit"),
            ("Gross Margin", "Profit Margin %"),
            ("Marketplace Margin", "Marketplace Margin %"),
            ("Loss-making Lines", "Loss-making Line %"),
            ("Return Rate", "Return Rate %")]) + [
        ("columnChart", (PAD, R1_Y, LEFT_W, R1_H), "Gross sales to gross profit bridge",
         [("ProfitBridge", "stage")], [M("Bridge Amount")]),
        ("barChart", (RIGHT_X, R1_Y, RIGHT_W, R1_H), "Margin by channel",
         [("FactSales", "channel")], [M("Profit Margin %")]),
        ("tableEx", (PAD, R2_Y, LEFT_W, 228), "Category profitability",
         [], [], (), [("DimProduct", "category", "Column"), M("Total Sales") + ("Measure",),
                      M("Gross Profit") + ("Measure",), M("Profit Margin %") + ("Measure",),
                      M("Loss-making Lines") + ("Measure",)]),
        ("barChart", (RIGHT_X, R2_Y, RIGHT_W, 228), "Loss-making lines by category",
         [("DimProduct", "category")], [M("Loss-making Lines")]),
        ("barChart", (PAD, R2_Y + 228 + GAP_PX, LEFT_W, BOTTOM - (R2_Y + 228 + GAP_PX)), "Return rate by category",
         [("DimProduct", "category")], [M("Return Rate %")]),
        ("barChart", (RIGHT_X, R2_Y + 228 + GAP_PX, RIGHT_W, BOTTOM - (R2_Y + 228 + GAP_PX)), "Fulfillment cost by channel",
         [("FactSales", "channel")], [M("Fulfillment Cost %")]),
    ]),
    ("Regional Performance",
     "Revenue, margin and channel mix by market \u00b7 Unmapped = 39 lines, 0.02% of revenue",
     cards([("North America", "Revenue North America"),
            ("Europe", "Revenue Europe"),
            ("APAC", "Revenue APAC"),
            ("LATAM", "Revenue LATAM"),
            ("MEA", "Revenue MEA")]) + [
        ("columnChart", (PAD, R1_Y, LEFT_W, R1_H), "Revenue and profit by region",
         [("DimRegion", "region")], [M("Total Sales"), M("Gross Profit")]),
        ("barChart", (RIGHT_X, R1_Y, RIGHT_W, R1_H), "Margin by region",
         [("DimRegion", "region")], [M("Profit Margin %")]),
        ("tableEx", (PAD, R2_Y, FULL_W, 212), "Regional scorecard",
         [], [], (), [("DimRegion", "region", "Column"), M("Total Sales") + ("Measure",),
                      M("Gross Profit") + ("Measure",), M("Profit Margin %") + ("Measure",),
                      M("Average Order Value") + ("Measure",), M("Fulfillment Cost %") + ("Measure",)]),
        ("columnChart", (PAD, R2_Y + 212 + GAP_PX, FULL_W, BOTTOM - (R2_Y + 212 + GAP_PX)), "Channel mix by region",
         [("DimRegion", "region")], [M("Total Sales")], [("FactSales", "channel")]),
    ]),
]

# Start from a clean pages tree: a stale visual folder from an earlier run would
# otherwise linger next to the new one with the same name.
import shutil
shutil.rmtree(os.path.join(RP, "definition", "pages"), ignore_errors=True)

page_ids = []
for title, subtitle, visuals in PAGES:
    pid = uid("page/" + title)
    page_ids.append(pid)
    dump(os.path.join(RP, "definition", "pages", pid, "page.json"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json",
        "name": pid,
        "displayName": title,
        "displayOption": "FitToPage",
        "height": PAGE_H,
        "width": PAGE_W,
    })
    for vid, obj in page_header(title, subtitle):
        dump(os.path.join(RP, "definition", "pages", pid, "visuals", vid, "visual.json"), obj)
    for spec in slicers() + list(visuals):
        vtype, box, vtitle = spec[0], spec[1], spec[2]
        if vtype == "caption":
            vid, obj = textbox(box, [para(vtitle, "10.5pt", "#64748B", align="center")],
                               title, "caption/" + vtitle)
            dump(os.path.join(RP, "definition", "pages", pid, "visuals", vid, "visual.json"), obj)
            continue
        cat = spec[3] if len(spec) > 3 else ()
        vals = spec[4] if len(spec) > 4 else ()
        series = spec[5] if len(spec) > 5 else ()
        tvals = spec[6] if len(spec) > 6 else None
        vid, obj = visual(vtype, box, vtitle, cat, vals, series, tvals, scope=title)
        dump(os.path.join(RP, "definition", "pages", pid, "visuals", vid, "visual.json"), obj)

dump(os.path.join(RP, "definition", "pages", "pages.json"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
    "pageOrder": page_ids,
    "activePageName": page_ids[0],
})

def chart_style(labels=True, legend="Top", show_legend=True):
    """Shared chart formatting: readable axes, light gridlines, no axis titles."""
    style = {
        "categoryAxis": [{"fontSize": 10, "showAxisTitle": False}],
        "valueAxis": [{"fontSize": 10.5, "showAxisTitle": False, "gridlineShow": True,
                       "gridlineColor": solid("#E8ECF2")}],
        "legend": [{"show": show_legend, "position": legend, "fontSize": 10.5}],
    }
    if labels:
        style["labels"] = [{"show": True, "fontSize": 10.5}]
    return style


THEME = {
    "name": "NorthPeakTheme",
    "dataColors": ["#0B1F3A", "#1F6FEB", "#00A88F", "#5AA9E6", "#E8A33D", "#D9534F", "#7A5AF8", "#B8B8B8"],
    "background": "#FFFFFF",
    "foreground": "#0B1F3A",
    "tableAccent": "#0B1F3A",
    "textClasses": {
        "callout": {"fontSize": 30, "fontFace": "Segoe UI Semibold", "color": "#0B1F3A"},
        "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": "#0B1F3A"},
        "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#0B1F3A"},
        "label": {"fontSize": 11, "fontFace": "Segoe UI", "color": "#475569"},
    },
    "visualStyles": {
        "*": {
            "*": {
                "background": [{"show": True, "color": solid("#FFFFFF"), "transparency": 0}],
                "border": [{"show": True, "color": solid("#E2E8F0"), "radius": 8}],
            }
        },
        # The category label under the value repeats the card title, so it is hidden;
        # the value itself is set large enough to read at Fit to page.
        "card": {
            "*": {
                "categoryLabels": [{"show": False}],
                "labels": [{"fontSize": 30, "fontFamily": "Segoe UI Semibold",
                            "color": solid("#0B1F3A")}],
            }
        },
        "barChart": {"*": chart_style()},
        "columnChart": {"*": chart_style()},
        "lineChart": {"*": chart_style(labels=False)},
        "donutChart": {"*": chart_style(labels=False, legend="Right")},
        "tableEx": {
            "*": {
                "columnHeaders": [{"fontSize": 10.5, "fontFamily": "Segoe UI Semibold",
                                    "fontColor": solid("#0B1F3A"), "backColor": solid("#F1F5F9")}],
                "values": [{"fontSize": 10.5,
                            "backColorPrimary": solid("#FFFFFF"),
                            "backColorSecondary": solid("#F8FAFC")}],
                "grid": [{"gridHorizontal": True, "gridHorizontalColor": solid("#E2E8F0"),
                          "gridVertical": False, "outlineColor": solid("#E2E8F0")}],
            }
        },
    },
}
dump(os.path.join(RP, "StaticResources", "RegisteredResources", "NorthPeakTheme.json"), THEME)

dump(os.path.join(RP, "definition", "report.json"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json",
    "themeCollection": {
        "customTheme": {
            "name": "NorthPeakTheme",
            "reportVersionAtImport": {"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"},
            "type": "RegisteredResources",
        }
    },
    "resourcePackages": [
        {
            "name": "RegisteredResources",
            "type": "RegisteredResources",
            "items": [{"name": "NorthPeakTheme", "path": "NorthPeakTheme", "type": "CustomTheme"}],
        }
    ],
    "settings": {"useEnhancedTooltips": False},
    "linguisticSchemaSyncVersion": 2,
})

dump(os.path.join(RP, "definition", "version.json"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
    "version": "2.0.0",
})

dump(os.path.join(RP, "definition.pbir"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
    "version": "4.0",
    "datasetReference": {"byPath": {"path": "../NorthPeak.SemanticModel"}},
})

dump(os.path.join(RP, ".platform"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "Report", "displayName": "NorthPeak"},
    "config": {"version": "2.0", "logicalId": uid("report")},
})

dump(os.path.join(OUT, "NorthPeak.pbip"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "version": "1.0",
    "artifacts": [{"report": {"path": "NorthPeak.Report"}}],
    "settings": {"enableAutoRecovery": True},
})

# ---------------------------------------------------------------------------
# 5. Report
# ---------------------------------------------------------------------------
n_vis = sum(len(p[2]) + 2 + len(FILTER_FIELDS) for p in PAGES)  # +2 page-header textboxes
print(f"PBIP written to {OUT}")
print(f"  tables:      {len(TABLES)}")
print(f"  measures:    {len(MEASURES)}")
print(f"  relationships:{len(RELATIONSHIPS)}")
print(f"  pages:       {len(PAGES)}  visuals: {n_vis}")

# ---------------------------------------------------------------------------
# 6. Structural validation
#    (catches a visual pointing at a table/measure that the model does not have,
#     which is the most common cause of a blank page in Power BI Desktop)
# ---------------------------------------------------------------------------
import glob
import re

ENTITIES = set(TABLES)
MEASURE_NAMES = {m[0] for m in MEASURES}
COLUMNS = {
    "FactSales": {"order_id", "date_key", "order_date", "customer_id", "product_id",
                  "region_id", "quantity", "unit_price", "discount_pct", "gross_sales",
                  "discount_amount", "net_sales", "realized_sales", "cogs", "shipping_cost",
                  "reverse_logistics_cost", "gross_profit", "order_status", "channel",
                  "payment_method", "promo_code", "is_realized", "is_returned", "Discount Band",
                  "Discount Band Order"},
    "DimCustomer": {"customer_id", "first_name", "last_name", "email", "signup_date", "country",
                    "region", "segment", "acquisition_channel", "is_unknown_member"},
    "DimProduct": {"product_id", "sku", "product_name", "category", "subcategory", "list_price",
                   "unit_cost", "launch_date", "supplier", "unit_margin", "list_margin_pct",
                   "is_missing_cost"},
    "DimDate": {"date_key", "date", "year", "quarter", "month", "month_name", "year_month",
                "iso_week", "day_of_week", "day_name", "is_weekend", "is_promo_period", "fiscal_year"},
    "DimRegion": {"region_id", "country", "region"},
    "CustomerRFM": {"customer_id", "recency_days", "frequency", "monetary", "gross_profit",
                    "first_order_date", "last_order_date", "r_score", "f_score", "m_score",
                    "rfm_cell", "rfm_segment"},
    "ProfitBridge": {"stage_order", "stage", "amount"},
    "_Measures": set(),
}

# 6a. Every model column must exist in its CSV.
#     A single mismatch here makes Power Query fail and blocks all queries, so it is
#     checked at build time rather than discovered on the user's screen.
TABLE_FILES = {
    "FactSales": "fact_sales.csv",
    "DimCustomer": "dim_customer.csv",
    "DimProduct": "dim_product.csv",
    "DimDate": "dim_date.csv",
    "DimRegion": "dim_region.csv",
    "FactMarketingSpend": "fact_marketing_spend.csv",
    "CustomerRFM": "dim_customer_rfm.csv",
    "ProfitBridge": "dim_profit_bridge.csv",
}
source_problems = []
for tname, fname in TABLE_FILES.items():
    path = os.path.join(ROOT, "data", "processed", fname)
    header = set(pd.read_csv(path, nrows=0).columns)
    tmdl = TABLES[tname]
    for line in tmdl.splitlines():
        s = line.strip()
        if s.startswith("sourceColumn:"):
            src = s.split(":", 1)[1].strip()
            if src not in header and "month_start" != src:
                source_problems.append(f"{tname}: sourceColumn '{src}' missing in {fname}")

if source_problems:
    print("  DATA BINDING FAILED:")
    for p in source_problems:
        print("   -", p)
    raise SystemExit(1)
print("  data binding: every sourceColumn exists in its CSV")

problems = []
for f in glob.glob(os.path.join(RP, "definition", "pages", "*", "visuals", "*", "visual.json")):
    obj = json.load(open(f, encoding="utf-8"))
    qs = obj["visual"].get("query", {}).get("queryState", {})
    for well, spec in qs.items():
        for p in spec["projections"]:
            fld = p["field"]
            kind, meta = next(iter(fld.items()))
            ent = meta["Expression"]["SourceRef"]["Entity"]
            prop = meta["Property"]
            if ent not in ENTITIES:
                problems.append(f"{os.path.basename(os.path.dirname(f))}: unknown table {ent}")
            elif kind == "Measure" and prop not in MEASURE_NAMES:
                problems.append(f"{os.path.basename(os.path.dirname(f))}: unknown measure {prop}")
            elif kind == "Column" and prop not in COLUMNS.get(ent, set()):
                problems.append(f"{os.path.basename(os.path.dirname(f))}: unknown column {ent}[{prop}]")

if problems:
    print("  VALIDATION FAILED:")
    for p in sorted(set(problems)):
        print("   -", p)
else:
    print("  validation: every visual field resolves to the model")

# 6b. The filter bar must exist on every page with the same four fields. A page
#     without one would lose the synced selection when the reader moves to it.
expected_groups = sorted(f"sync/{e}/{p}" for _l, e, p in FILTER_FIELDS)
bar = {}
for f in glob.glob(os.path.join(RP, "definition", "pages", "*", "visuals", "*", "visual.json")):
    obj = json.load(open(f, encoding="utf-8"))
    if obj["visual"].get("visualType") == "slicer":
        page = os.path.normpath(f).split(os.sep)[-4]
        bar.setdefault(page, []).append(obj["visual"]["syncGroup"]["groupName"])
bar_problems = [p for p, g in bar.items() if sorted(g) != expected_groups]
if bar_problems or len(bar) != len(PAGES):
    print("  FILTER BAR FAILED:", bar_problems or "a page has no slicers")
    raise SystemExit(1)
print(f"  filter bar:  {len(FILTER_FIELDS)} synced slicers on each of {len(PAGES)} pages")

# 6c. Layout: one grid. Every container starts and ends on a page or card-column
#     edge, which is what makes the gutters uniform, and the lowest band on each
#     page ends on BOTTOM. A box that breaks the grid shows up as a visual that is
#     a few pixels off its neighbours, the first thing a reader notices.
col_left = [round(PAD + i * (CARD_W + GUT), 1) for i in range(5)]
col_right = [round(x + CARD_W, 1) for x in col_left]
left_edges = {round(PAD, 1), round(RIGHT_X, 1)} | set(col_left)
right_edges = {round(PAGE_W - PAD, 1), round(RIGHT_X - GUT, 1)} | set(col_right)
layout_problems = []
page_bottoms = {}
for f in glob.glob(os.path.join(RP, "definition", "pages", "*", "visuals", "*", "visual.json")):
    obj = json.load(open(f, encoding="utf-8"))
    pos = obj["position"]
    left = round(pos["x"], 1)
    right = round(pos["x"] + pos["width"], 1)
    bottom = round(pos["y"] + pos["height"], 1)
    page = os.path.normpath(f).split(os.sep)[-4]
    if not any(abs(left - e) <= 1.2 for e in left_edges):
        layout_problems.append(f"{page[:8]}: left edge {left} is off the grid")
    if not any(abs(right - e) <= 1.2 for e in right_edges):
        layout_problems.append(f"{page[:8]}: right edge {right} is off the grid")
    if bottom > BOTTOM + 0.5:
        layout_problems.append(f"{page[:8]}: {obj['visual']['visualType']} runs past {BOTTOM}")
    page_bottoms[page] = max(page_bottoms.get(page, 0), bottom)
for page, bottom in page_bottoms.items():
    if abs(bottom - BOTTOM) > 0.5:
        layout_problems.append(f"{page[:8]}: lowest band ends on {bottom}, not {BOTTOM}")

if layout_problems:
    print("  LAYOUT FAILED:")
    for p in sorted(set(layout_problems)):
        print("   -", p)
    raise SystemExit(1)
print(f"  layout:      on one grid, every page ends on {BOTTOM}")
