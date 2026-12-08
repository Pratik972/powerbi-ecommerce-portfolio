"""
Draw the two diagrams used in the documentation: the star-schema model
(powerbi/data_model.png) and the pipeline overview (assets/images/project_architecture.png).

Both are plain SVG written to scripts/_mockups/ and rendered with headless Chrome.
The five dashboard screenshots in assets/dashboard_screenshots/ are exports from
Power BI Desktop (File > Export > Image), not generated here.

Usage:  python scripts/04_build_diagrams.py
"""

import os
import subprocess
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = os.path.join(ROOT, "scripts", "_mockups")
PBI = os.path.join(ROOT, "powerbi")
IMAGES = os.path.join(ROOT, "assets", "images")
for d in (TMP, PBI, IMAGES):
    os.makedirs(d, exist_ok=True)

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def box(x, y, w, h, title, fields, color="#1F6FEB", subtitle=""):
    rows = "".join(
        f'<text x="{x+12}" y="{y+58+i*15}" font-size="10" fill="#3C4E66">{f}</text>' for i, f in enumerate(fields))
    sub = f'<text x="{x+w-12}" y="{y+34}" font-size="8.5" fill="#8595A8" text-anchor="end">{subtitle}</text>' if subtitle else ""
    return (f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#fff" stroke="{color}" stroke-width="1.4"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="26" rx="6" fill="{color}"/>'
            f'<text x="{x+12}" y="{y+18}" font-size="11.5" font-weight="700" fill="#fff">{title}</text>{sub}{rows}</g>')

model_svg = f"""<svg viewBox="0 0 1400 840" width="1400" height="840">
<rect width="1400" height="840" fill="#F4F6FA"/>
<text x="40" y="46" font-size="22" font-weight="700" fill="#0F1E33">Star schema - EcommerceAnalytics</text>
<text x="40" y="70" font-size="12" fill="#6B7A90">One fact table at order-line grain, four conformed dimensions, one supporting marketing fact. Single-direction relationships.</text>
{box(520, 240, 320, 350, "FactSales", ["OrderLineKey (PK)", "OrderID", "DateKey (FK)", "CustomerID (FK)", "ProductID (FK)", "RegionID (FK)",
                                       "Quantity", "UnitPrice", "DiscountPct", "GrossSales", "DiscountAmount", "NetSales", "RealizedSales",
                                       "COGS", "ShippingCost", "GrossProfit", "OrderStatus", "Channel"], "#0B1F3A", "137,240 rows")}
{box(60, 110, 300, 185, "DimCustomer", ["CustomerID (PK)", "SignupDate", "Country", "Region", "Segment", "AcquisitionChannel", "Email", "IsUnknownMember"], "#1F6FEB", "40,001 rows")}
{box(60, 480, 300, 110, "DimRegion", ["RegionID (PK)", "Country", "Region"], "#7A5AF8", "13 rows")}
{box(1040, 110, 300, 200, "DimProduct", ["ProductID (PK)", "SKU", "ProductName", "Category", "SubCategory", "ListPrice", "UnitCost", "LaunchDate", "ListMarginPct"], "#00A88F", "405 rows")}
{box(1040, 480, 300, 185, "DimDate", ["DateKey (PK)", "Date", "Year", "Quarter", "Month", "YearMonth", "IsPromoPeriod", "FiscalYear"], "#E8A33D", "1,096 rows")}
{box(520, 640, 320, 120, "FactMarketingSpend", ["MonthKey", "Region", "Channel", "Spend"], "#5AA9E6", "540 rows")}
<line x1="360" y1="200" x2="520" y2="300" stroke="#93A2B5" stroke-width="2"/>
<line x1="360" y1="535" x2="520" y2="505" stroke="#93A2B5" stroke-width="2"/>
<line x1="1040" y1="210" x2="840" y2="300" stroke="#93A2B5" stroke-width="2"/>
<line x1="1040" y1="565" x2="840" y2="505" stroke="#93A2B5" stroke-width="2"/>
<line x1="680" y1="640" x2="680" y2="590" stroke="#93A2B5" stroke-width="2" stroke-dasharray="4 3"/>
<text x="390" y="292" font-size="9" fill="#6B7A90">1 : *</text>
<text x="390" y="516" font-size="9" fill="#6B7A90">1 : *</text>
<text x="900" y="292" font-size="9" fill="#6B7A90">1 : *</text>
<text x="900" y="516" font-size="9" fill="#6B7A90">1 : *</text>
<g><rect x="1040" y="700" width="300" height="110" rx="6" fill="#fff" stroke="#DCE3EE"/>
<text x="1056" y="722" font-size="10.5" font-weight="700" fill="#0F1E33">Modelling rules</text>
<text x="1056" y="740" font-size="9.5" fill="#3C4E66">Fact grain: one order line</text>
<text x="1056" y="757" font-size="9.5" fill="#3C4E66">Hidden keys, no bidirectional filters</text>
<text x="1056" y="774" font-size="9.5" fill="#3C4E66">Measures in a dedicated table</text>
<text x="1056" y="791" font-size="9.5" fill="#3C4E66">Date table marked as date table</text></g>
<g><rect x="60" y="700" width="430" height="110" rx="6" fill="#fff" stroke="#DCE3EE"/>
<text x="76" y="722" font-size="10.5" font-weight="700" fill="#0F1E33">Why this grain works</text>
<text x="76" y="740" font-size="9.5" fill="#3C4E66">Order metrics (AOV, orders) use DISTINCTCOUNT(OrderID)</text>
<text x="76" y="757" font-size="9.5" fill="#3C4E66">Line metrics (units, margin) aggregate naturally</text>
<text x="76" y="774" font-size="9.5" fill="#3C4E66">Returns stay visible instead of being deleted</text>
<text x="76" y="791" font-size="9.5" fill="#3C4E66">Marketing spend joins on month, region and channel</text></g>
</svg>"""

with open(os.path.join(TMP, "model.html"), "w", encoding="utf-8") as fh:
    fh.write(f"<!doctype html><html><body style='margin:0'>{model_svg}</body></html>")
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=1.5", "--window-size=1400,840",
                f"--screenshot={os.path.join(PBI, 'data_model.png')}",
                "file:///" + urllib.parse.quote(os.path.join(TMP, "model.html").replace("\\", "/"))],
               check=True, capture_output=True, timeout=120)
print("rendered data_model.png")

# --------------------------------------------------------------------------
# ARCHITECTURE / PIPELINE
# --------------------------------------------------------------------------
def stage(x, y, w, h, n, title, lines, color):
    body = "".join(f'<text x="{x+16}" y="{y+66+i*16}" font-size="10.5" fill="#3C4E66">{l}</text>' for i, l in enumerate(lines))
    return (f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="{color}" stroke-width="1.5"/>'
            f'<circle cx="{x+28}" cy="{y+28}" r="14" fill="{color}"/>'
            f'<text x="{x+28}" y="{y+33}" font-size="12" font-weight="700" fill="#fff" text-anchor="middle">{n}</text>'
            f'<text x="{x+52}" y="{y+27}" font-size="12.5" font-weight="700" fill="#0F1E33">{title}</text>{body}</g>')


arch_svg = f"""<svg viewBox="0 0 1400 700" width="1400" height="700">
<rect width="1400" height="700" fill="#F4F6FA"/>
<text x="40" y="52" font-size="24" font-weight="700" fill="#0F1E33">Project architecture - from raw exports to executive decisions</text>
<text x="40" y="78" font-size="12.5" fill="#6B7A90">Reproducible pipeline: every number in the dashboard and the reports is produced by the scripts and SQL committed in this repository.</text>
{stage(40, 130, 250, 190, "1", "Raw extracts", ["raw_orders.csv (140,334)", "raw_customers.csv (40,800)", "raw_products.csv (411)", "raw_marketing_spend.csv", "Deliberate source defects"], "#8595A8")}
{stage(330, 130, 250, 190, "2", "SQL cleaning", ["TRIM / UPPER / REPLACE", "ROW_NUMBER deduplication", "Referential integrity", "Date spine generation", "Assertion pack (PASS/FAIL)"], "#1F6FEB")}
{stage(620, 130, 250, 190, "3", "Star schema", ["FactSales (137,240)", "DimCustomer / DimProduct", "DimDate / DimRegion", "FactMarketingSpend", "v_sales_realised view"], "#00A88F")}
{stage(910, 130, 250, 190, "4", "Analytics layer", ["7 analytical SQL scripts", "RFM / cohorts / ABC", "DAX measure library", "5-page Power BI model", "Row-level date intelligence"], "#7A5AF8")}
{stage(1200, 130, 160, 190, "5", "Decisions", ["Exec pack", "Retention plays", "Pricing rules", "Market reviews"], "#E8A33D")}
<line x1="290" y1="225" x2="330" y2="225" stroke="#93A2B5" stroke-width="2" marker-end="url(#a)"/>
<line x1="580" y1="225" x2="620" y2="225" stroke="#93A2B5" stroke-width="2"/>
<line x1="870" y1="225" x2="910" y2="225" stroke="#93A2B5" stroke-width="2"/>
<line x1="1160" y1="225" x2="1200" y2="225" stroke="#93A2B5" stroke-width="2"/>
<rect x="40" y="380" width="1320" height="130" rx="8" fill="#0B1F3A"/>
<text x="66" y="414" font-size="13" font-weight="700" fill="#fff">Governed definitions</text>
<text x="66" y="440" font-size="11" fill="#A9BCD4">Net Sales  =  realised sales on delivered or shipped lines. Returns and cancellations are excluded from revenue and analysed separately.</text>
<text x="66" y="462" font-size="11" fill="#A9BCD4">Active Customer  =  any customer with at least one realised order in the period.   Repeat Rate  =  customers with 2+ lifetime orders / all buyers.</text>
<text x="66" y="484" font-size="11" fill="#A9BCD4">Retention  =  customers active in the prior 12 months who order again in the current 12 months.   Gross Margin  =  (Net Sales - COGS - shipping - reverse logistics) / Net Sales.</text>
<rect x="40" y="545" width="420" height="110" rx="8" fill="#fff" stroke="#DCE3EE"/>
<text x="60" y="572" font-size="12" font-weight="700" fill="#0F1E33">Reproducibility</text>
<text x="60" y="594" font-size="10.5" fill="#3C4E66">python scripts/01_generate_data.py</text>
<text x="60" y="612" font-size="10.5" fill="#3C4E66">python scripts/02_run_sql.py  (DuckDB validation)</text>
<text x="60" y="630" font-size="10.5" fill="#3C4E66">python scripts/04_build_diagrams.py</text>
<rect x="490" y="545" width="430" height="110" rx="8" fill="#fff" stroke="#DCE3EE"/>
<text x="510" y="572" font-size="12" font-weight="700" fill="#0F1E33">Quality gates</text>
<text x="510" y="594" font-size="10.5" fill="#3C4E66">0 duplicate order lines at load</text>
<text x="510" y="612" font-size="10.5" fill="#3C4E66">0 unresolved foreign keys in the fact table</text>
<text x="510" y="630" font-size="10.5" fill="#3C4E66">Revenue reconciliation raw vs clean documented</text>
<rect x="950" y="545" width="410" height="110" rx="8" fill="#fff" stroke="#DCE3EE"/>
<text x="970" y="572" font-size="12" font-weight="700" fill="#0F1E33">Stack</text>
<text x="970" y="594" font-size="10.5" fill="#3C4E66">PostgreSQL-compatible SQL (validated on DuckDB)</text>
<text x="970" y="612" font-size="10.5" fill="#3C4E66">Power BI Desktop / Service, DAX, star schema</text>
<text x="970" y="630" font-size="10.5" fill="#3C4E66">Python (pandas) for the reproducible data build</text>
</svg>"""

with open(os.path.join(TMP, "arch.html"), "w", encoding="utf-8") as fh:
    fh.write(f"<!doctype html><html><body style='margin:0'>{arch_svg}</body></html>")
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=1.5", "--window-size=1400,700",
                f"--screenshot={os.path.join(IMAGES, 'project_architecture.png')}",
                "file:///" + urllib.parse.quote(os.path.join(TMP, "arch.html").replace("\\", "/"))],
               check=True, capture_output=True, timeout=120)
print("rendered project_architecture.png")
