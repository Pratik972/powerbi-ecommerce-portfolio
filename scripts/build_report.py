"""Build the PBIR report definition (4 pages, ~30 visuals) for the project.

Idempotent: rewrites EcommerceSales.Report/definition/pages from scratch with
deterministic ids, so re-running it after an edit gives the same output.

Usage:  python scripts/build_report.py
"""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "EcommerceSales.Report"
PAGES = REPORT / "definition" / "pages"

SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.0.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"

NS = uuid.UUID("6f1c1d3a-9b2e-4c77-8a55-2d9e0b7c4400")
W, H = 1280, 720
M = 24      # outer margin
G = 16      # gutter


def gid(*parts: str) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


# ---------------------------------------------------------------- field helpers
def col(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def proj(field: dict, ref: str) -> dict:
    native = ref.split(".")[-1]
    return {"field": field, "queryRef": ref, "nativeQueryRef": native}


def c(entity: str, prop: str) -> dict:
    return proj(col(entity, prop), f"{entity}.{prop}")


def m(name: str) -> dict:
    return proj(meas(name), f"_Measures.{name}")


# ---------------------------------------------------------------- visual builder
class Page:
    def __init__(self, name: str, display: str):
        self.name = gid("page", name)
        self.display = display
        self.visuals: list[dict] = []

    def add(self, kind: str, x: float, y: float, w: float, h: float,
            state: dict, sort: list | None = None, title: str | None = None) -> None:
        """kind: visualType; state: {role: [projections]}; sort: [(field, ref, desc)]"""
        query: dict = {
            "queryState": {role: {"projections": projs} for role, projs in state.items()}
        }
        if sort:
            query["sortDefinition"] = {
                "sort": [
                    {"field": f, "direction": "Descending" if desc else "Ascending"}
                    for f, _ref, desc in sort
                ]
            }
        visual: dict = {"visualType": kind, "query": query, "drillFilterOtherVisuals": True}
        if title:
            visual["visualContainerObjects"] = {
                "title": [
                    {"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}
                ]
            }
        self.visuals.append({
            "name": gid("visual", self.display, kind, str(x), str(y), title or "", str(len(self.visuals))),
            "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": len(self.visuals)},
            "visual": visual,
        })

    # convenience wrappers -------------------------------------------------
    def card(self, x, y, w, h, measure):
        self.add("card", x, y, w, h, {"Values": [m(measure)]}, title=measure)

    def kpis(self, names):
        """Row of cards across the full width."""
        n = len(names)
        w = (W - 2 * M - G * (n - 1)) / n
        for i, name in enumerate(names):
            self.card(M + i * (w + G), M, w, 96, name)

    def line(self, x, y, w, h, measure, title=None):
        self.add("lineChart", x, y, w, h,
                 {"Category": [c("Date", "MonthYear")], "Y": [m(measure)]}, title=title)

    def line_multi(self, x, y, w, h, measures, title=None):
        self.add("lineChart", x, y, w, h,
                 {"Category": [c("Date", "MonthYear")], "Y": [m(n) for n in measures]}, title=title)

    def bar(self, x, y, w, h, entity, prop, measures, title=None, desc=True):
        self.add("barChart", x, y, w, h,
                 {"Category": [c(entity, prop)], "Y": [m(n) for n in measures]},
                 sort=[(meas(measures[0]), "", desc)], title=title)

    def column(self, x, y, w, h, entity, prop, measures, title=None):
        self.add("columnChart", x, y, w, h,
                 {"Category": [c(entity, prop)], "Y": [m(n) for n in measures]}, title=title)

    def donut(self, x, y, w, h, entity, prop, measure, title=None):
        self.add("donutChart", x, y, w, h,
                 {"Category": [c(entity, prop)], "Y": [m(measure)]}, title=title)

    def matrix(self, x, y, w, h, rows, values, title=None):
        self.add("pivotTable", x, y, w, h,
                 {"Rows": [c(e, p) for e, p in rows], "Values": [m(n) for n in values]}, title=title)

    def table(self, x, y, w, h, columns, measures, title=None):
        self.add("tableEx", x, y, w, h,
                 {"Values": [c(e, p) for e, p in columns] + [m(n) for n in measures]}, title=title)


# ---------------------------------------------------------------- pages
def build() -> list[Page]:
    # ---------------- 1. Overview ----------------
    p1 = Page("overview", "Overview")
    p1.kpis(["Total Sales", "Orders", "Gross Margin %", "Avg Order Value", "Active Customers"])
    p1.line_multi(M, 136, 688, 280, ["Total Sales", "Sales LY"], title="Total Sales vs Last Year")
    p1.bar(728, 136, W - M - 728, 280, "Product", "Category", ["Total Sales"],
           title="Sales by Category")
    p1.donut(M, 432, 392, 264, "Sales", "Channel", "Total Sales", title="Channel Mix")
    p1.matrix(432, 432, W - M - 432, 264, [("Customer", "Segment")],
              ["Total Sales", "Orders", "Gross Margin %"], title="Segment Performance")

    # ---------------- 2. Sales Trends ----------------
    p2 = Page("trends", "Sales Trends")
    p2.kpis(["Sales YTD", "Sales QTD", "Sales MTD", "Sales YoY %"])
    p2.line_multi(M, 136, W - 2 * M, 268, ["Total Sales", "Sales 3M Rolling"],
                  title="Monthly Sales with 3-Month Rolling Average")
    p2.column(M, 420, 608, 276, "Sales", "Channel", ["Total Sales", "Gross Profit"],
              title="Revenue and Profit by Channel")
    p2.matrix(648, 420, W - M - 648, 276, [("Date", "QuarterName")],
              ["Total Sales", "Sales MoM %", "Avg Discount %"], title="Quarterly Summary")

    # ---------------- 3. Products ----------------
    p3 = Page("products", "Products")
    p3.table(M, M, 616, 300,
             [("Product", "ProductName")],
             ["Total Sales", "Units Sold", "Gross Margin %", "Product Rank"],
             title="Product Detail")
    p3.bar(656, M, W - M - 656, 300, "Product", "SubCategory", ["Gross Profit"],
           title="Gross Profit by Sub-Category")
    p3.column(M, 340, 616, 356, "Product", "Category", ["Total Sales", "Gross Profit"],
              title="Sales and Profit by Category")
    p3.matrix(656, 340, W - M - 656, 356, [("Product", "Category"), ("Product", "SubCategory")],
              ["Total Sales", "% of Total Sales", "Avg Discount %"], title="Category Contribution")

    # ---------------- 4. Customers ----------------
    p4 = Page("customers", "Customers")
    p4.kpis(["Repeat Customer %", "Sales per Customer", "Active Customers", "Avg Order Value"])
    p4.bar(M, 136, 616, 268, "Customer", "Country", ["Total Sales"], title="Sales by Country")
    p4.matrix(656, 136, W - M - 656, 268, [("Date", "Year"), ("Customer", "Segment")],
              ["Total Sales", "Active Customers"], title="Sales by Year and Segment")
    p4.table(M, 420, W - 2 * M, 276,
             [("Customer", "CustomerName"), ("Customer", "Country")],
             ["Orders", "Total Sales", "Sales per Customer"], title="Top Customers")

    return [p1, p2, p3, p4]


def main() -> None:
    pages = build()

    if PAGES.exists():
        shutil.rmtree(PAGES)
    PAGES.mkdir(parents=True)

    for page in pages:
        folder = PAGES / page.name
        folder.mkdir()
        (folder / "page.json").write_text(json.dumps({
            "$schema": SCHEMA_PAGE,
            "name": page.name,
            "displayName": page.display,
            "displayOption": "FitToPage",
            "height": H,
            "width": W,
        }, indent=2) + "\n", encoding="utf-8")

        for visual in page.visuals:
            vdir = folder / "visuals" / visual["name"]
            vdir.mkdir(parents=True)
            (vdir / "visual.json").write_text(json.dumps({
                "$schema": SCHEMA_VISUAL, **visual,
            }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    (PAGES / "pages.json").write_text(json.dumps({
        "$schema": SCHEMA_PAGES,
        "pageOrder": [p.name for p in pages],
        "activePageName": pages[0].name,
    }, indent=2) + "\n", encoding="utf-8")

    total = sum(len(p.visuals) for p in pages)
    print(f"pages {len(pages)} | visuals {total}")
    for p in pages:
        print(f"  {p.display:14} {len(p.visuals)} visuals  {p.name}")


if __name__ == "__main__":
    main()
