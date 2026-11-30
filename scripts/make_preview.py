"""Render docs/images/dataset-overview.png from the committed CSVs.

The numbers are recomputed here exactly as the DAX measures define them
(LineAmount = Quantity * UnitPrice * (1 - DiscountPct)), so the picture in the
README is a view of the same rows the report consumes - not a mock-up.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ft2font import FT2Font
from matplotlib.font_manager import findfont, FontProperties

# Windows consoles default to cp1252, which cannot encode the rupee sign.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "docs" / "images" / "dataset-overview.png"

ACCENT = "#2f6fed"
DARK = "#111827"
MUTED = "#6b7280"
GRID = "#e5e7eb"

# Rupee sign is not in every DejaVu build; fall back to "Rs " rather than render tofu.
try:
    cmap = FT2Font(findfont(FontProperties(family="DejaVu Sans"))).get_charmap()
    CUR = "\u20b9" if 0x20B9 in cmap else "Rs "
except Exception:
    CUR = "Rs "


def inr(value: float) -> str:
    """Indian short scale: 1,23,456 -> 1.23L, 1,23,45,678 -> 1.23Cr."""
    if abs(value) >= 1e7:
        return f"{CUR}{value / 1e7:.2f}Cr"
    if abs(value) >= 1e5:
        return f"{CUR}{value / 1e5:.1f}L"
    if abs(value) >= 1e3:
        return f"{CUR}{value / 1e3:.0f}k"
    return f"{CUR}{value:.0f}"


def main() -> None:
    sales = pd.read_csv(DATA / "sales.csv", parse_dates=["OrderDate"])
    products = pd.read_csv(DATA / "products.csv")

    sales["LineAmount"] = (
        sales["Quantity"] * sales["UnitPrice"] * (1 - sales["DiscountPct"])
    )
    sales["LineCost"] = sales["Quantity"] * sales["ProductID"].map(
        products.set_index("ProductID")["UnitCost"]
    )

    monthly = sales.set_index("OrderDate")["LineAmount"].resample("MS").sum()
    rolling = monthly.rolling(3).mean()
    by_category = (
        sales.merge(products[["ProductID", "Category"]], on="ProductID")
        .groupby("Category")["LineAmount"]
        .sum()
        .sort_values()
    )

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED,
        "text.color": DARK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
    })

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13, 5.0), dpi=150, gridspec_kw={"width_ratios": [1.75, 1]}
    )
    fig.patch.set_facecolor("white")

    # Left: monthly revenue with a 3-month rolling average (the report's "Sales 3M Rolling").
    ax1.plot(monthly.index, monthly.values, color=ACCENT, linewidth=2.0, label="Monthly revenue")
    ax1.fill_between(monthly.index, monthly.values, color=ACCENT, alpha=0.10)
    ax1.plot(monthly.index, rolling.values, color=DARK, linewidth=1.4,
             linestyle=(0, (4, 3)), label="3-month rolling average")
    ax1.set_title("Revenue by month", loc="left", fontsize=13, fontweight="bold", pad=12)
    ax1.set_ylabel("Revenue", fontsize=9)
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: inr(v)))
    ax1.grid(axis="y", color=GRID, linewidth=0.8)
    ax1.set_axisbelow(True)
    for side in ("top", "right"):
        ax1.spines[side].set_visible(False)
    ax1.legend(frameon=False, fontsize=9, loc="upper left")
    ax1.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %y"))
    ax1.tick_params(axis="x", labelsize=9)

    # Right: category mix - the same breakdown as the Overview page donut.
    bars = ax2.barh(by_category.index, by_category.values, color=ACCENT, height=0.62)
    bars[-1].set_color(DARK)
    ax2.set_title("Revenue by category", loc="left", fontsize=13, fontweight="bold", pad=12)
    # Values sit on the bars, so the axis ticks are noise - drop them entirely.
    ax2.set_xticks([])
    ax2.grid(False)
    for side in ("top", "right", "bottom"):
        ax2.spines[side].set_visible(False)
    ax2.bar_label(bars, labels=[inr(v) for v in by_category.values],
                  padding=6, fontsize=9, color=DARK)
    ax2.margins(x=0.22)
    ax2.tick_params(axis="y", labelsize=9.5)

    revenue = sales["LineAmount"].sum()
    fig.text(
        0.007, 0.015,
        f"Computed from data/sales.csv  ·  {len(sales):,} order lines  ·  "
        f"{sales['OrderID'].nunique():,} orders  ·  {inr(revenue)} revenue",
        fontsize=8.5, color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT.relative_to(ROOT)}  ({OUT.stat().st_size / 1024:.0f} KB)")

    gross_margin = 1 - sales["LineCost"].sum() / revenue
    repeat = (
        sales.groupby("CustomerID")["OrderID"].nunique().gt(1).mean()
    )
    print(f"rows={len(sales):,} orders={sales['OrderID'].nunique():,} "
          f"revenue={CUR}{revenue:,.0f} margin={gross_margin:.1%} "
          f"repeat_customers={repeat:.1%} "
          f"aov={CUR}{revenue / sales['OrderID'].nunique():,.0f}")
    print(f"range={sales['OrderDate'].min():%Y-%m-%d}..{sales['OrderDate'].max():%Y-%m-%d} "
          f"categories={list(by_category.index)}")


if __name__ == "__main__":
    main()
