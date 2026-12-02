# Insights Report

**NorthPeak Commerce · FY2023–FY2025 · prepared for the Executive Committee**
Data as at 28-Dec-2025 · Currency USD · All figures reconciled to `sql/07_executive_kpis.sql`

---

## Executive frame

Revenue grew from **$6.02M to $9.57M** in two years, but gross margin barely moved (19.09% → 19.94%) and
growth halved in year two (**34.3% → 18.3%**). The business is buying revenue it does not retain, at a
price it cannot sustain, in channels that convert poorly to profit.

Three numbers frame the whole conversation:

| Signal | FY2023 | FY2024 | FY2025 | Direction |
|---|---:|---:|---:|---|
| Net revenue | $6,024,432 | $8,091,714 | $9,573,165 | ▲ growth decelerating |
| Gross margin % | 19.09% | 19.61% | 19.94% | ▲ flat, not improving |
| Revenue per active customer | $434 | $469 | $477 | ▲ +1.9% YoY |
| Active customers | 13,881 | 17,266 | 20,059 | ▲ +16.2% YoY |

**Growth is customer-count driven, not value driven.** Customers grew 16.2% while revenue per customer
grew 1.9%. That is a sustainable model only if those customers stay — and they do not (Finding 5).

---

## Method

| Step | What was done | Artefact |
|---|---|---|
| 1 | 140,334 raw order lines profiled for defects | `sql/01_data_cleaning.sql` §1 |
| 2 | Cleaned to 137,240 lines (2.20% excluded), 0 duplicates, 0 orphan keys | `sql/01_data_cleaning.sql` §7 |
| 3 | Star schema built at order-line grain | `powerbi/data_model.png` |
| 4 | Seven analytical scripts executed, 60+ result sets reviewed | `sql/02`–`07` |
| 5 | Every figure traced back to an order-line query and reconciled to finance | §8 of this document |

---

## Finding 1 — Growth is decelerating and acquisition-led

| Metric | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| Net revenue | $6,024,432 | $8,091,714 | $9,573,165 |
| YoY growth | — | **+34.3%** | **+18.3%** |
| Orders | 21,050 | 27,947 | 33,023 |
| AOV | $286.16 | $289.46 | $289.88 |
| Active customers | 13,881 | 17,266 | 20,059 |

**Why it matters.** AOV is flat to within $3 across three years. Every dollar of growth has come from
more orders and more customers, not from basket value or pricing power.

**Root cause.** The acquisition engine is working; the retention engine is not. With 12-month retention at
**38.0%**, roughly three in five customers from last year did not buy this year, so the business must
replace them before it can grow.

---

## Finding 2 — Electronics is a revenue engine attached to a margin problem

| Category | Revenue | Share | Gross margin | Share of gross profit |
|---|---:|---:|---:|---:|
| Electronics | $12,778,618 | **54.0%** | **10.2%** | 28.3% |
| Home & Kitchen | $3,202,503 | 13.5% | 24.5% | 17.1% |
| Apparel & Footwear | $2,887,081 | 12.2% | 32.3% | 20.4% |
| Sports & Outdoors | $2,434,943 | 10.3% | 27.2% | 14.5% |
| Beauty & Personal Care | $1,490,007 | 6.3% | **43.6%** | 14.2% |
| Pet Supplies | $890,562 | 3.8% | 35.3% | 6.9% |

**Why it matters.** More than half of revenue earns a margin roughly half the company average. A 1-point
margin improvement in Electronics is worth more than doubling Beauty's gross profit.

**Root cause.** Electronics carries the highest discount exposure (it absorbs most marketplace and
promotional volume) and the deepest price competition, while Beauty and Pet carry genuine pricing power.

---

## Finding 3 — Marketplace discounting is the largest single value leak

| Channel | Revenue | Share | Avg discount | Gross margin |
|---|---:|---:|---:|---:|
| Website | $10,407,427 | 43.9% | 14.7% | **22.7%** |
| Mobile App | $8,980,272 | 37.9% | 17.7% | 20.0% |
| Marketplace | $4,296,016 | 18.1% | **25.7%** | **11.3%** |

**Media efficiency by channel (ROAS)**

| Year | Website | Mobile App | Marketplace |
|---|---:|---:|---:|
| FY2023 | 14.99x | 17.62x | **10.15x** |
| FY2024 | 13.70x | 16.40x | 8.37x |
| FY2025 | 12.18x | 14.38x | **6.13x** |

Marketplace media spend rose **147%** between FY2023 and FY2025 ($112,907 → $279,283) while ROAS fell by
**40%**. The channel is absorbing budget at precisely the moment it stops paying back.

**Why it matters.** Reallocating even 30% of Marketplace spend to the App, at current ROAS, is worth
roughly **$0.13M of annual gross profit** with no incremental budget.

---

## Finding 4 — Discount depth has a hard margin cliff

| Discount band | Revenue | Share of revenue | Gross margin |
|---|---:|---:|---:|
| 0–5% | $686,678 | 2.9% | **32.3%** |
| 5–15% | $8,856,740 | 37.4% | 25.7% |
| 15–25% | $10,579,766 | 44.7% | 18.0% |
| 25–30% | $2,398,425 | 10.1% | **9.7%** |
| 30–40% | $1,111,106 | 4.7% | **1.2%** |
| 40%+ | $50,999 | 0.2% | **-12.9%** |

**Why it matters.** The relationship is close to linear and unforgiving: each 10 points of discount costs
roughly 8 points of margin. Everything above 25% is doing little more than moving inventory.

**Root cause.** Promotional depth is set by channel (Marketplace) and season (November/December), not by
product elasticity. Fixed, blanket discount rules are applied to products with very different margin
structures.

---

## Finding 5 — Half the customer base never buys twice

| Metric | Value |
|---|---:|
| Buying customers (three years) | 38,798 |
| Customers with only one order | 19,186 (**49.5%**) |
| Repeat purchase rate | **50.5%** |
| Customers with 2 orders | 9,051 |
| Customers with 3–4 orders | 7,403 |
| Customers with 5+ orders | 3,158 |
| Average lifetime value | **$610** |

**Average retention curve (share of a cohort ordering in month N after acquisition)**

| Month | M0 | M1 | M2 | M3 | M4 | M6 | M9 | M12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Average retention | 100% | **14.5%** | 11.2% | 8.8% | 7.0% | 5.8% | 4.9% | **4.8%** |

**Why it matters.** The decay is steep in the first 90 days — most of the lifetime value is decided in the
first two months after acquisition. Onboarding, not long-term loyalty, is where the leak is largest.

**Repurchase cohort quality**

| Cohort year | Customers | Any repeat in M1+ | M3+ | M6+ |
|---|---:|---:|---:|---:|
| 2023 | 13,881 | 57.3% | 47.4% | 39.2% |
| 2024 | 11,958 | 54.1% | 43.3% | 33.4% |

Newer cohorts repurchase less often than older ones — a leading indicator that acquisition quality is
declining, not just acquisition volume.

---

## Finding 6 — A small group of customers carries the P&L, and part of it is leaving

| RFM segment | Customers | % of base | Lifetime revenue | % of revenue | Avg recency |
|---|---:|---:|---:|---:|---:|
| Champions | 5,393 | 13.9% | $7,761,264 | **32.8%** | 101 days |
| Potential Loyalist | 9,072 | 23.4% | $5,262,682 | 22.2% | 268 days |
| Cannot Lose Them | 2,988 | 7.7% | $3,514,390 | 14.8% | **659 days** |
| Loyal Customers | 4,733 | 12.2% | $1,833,671 | 7.7% | 102 days |
| At Risk | 5,178 | 13.3% | $2,058,846 | 8.7% | **720 days** |
| Lost | 4,382 | 11.3% | $1,228,986 | 5.2% | 886 days |

Concentration: the top 10% of customers generate **38.0%** of revenue; the top 20% generate **57.2%**;
the top 1% alone generate **7.2%**.

**Why it matters.** **$5.57M of historical revenue** sits in segments that have not ordered in roughly two
years. That is not a marketing problem, it is a revenue-recovery opportunity with a known addressable list.

---

## Finding 7 — Regional economics diverge sharply

| Region | Revenue | Share | YoY growth | Gross margin | Shipping % of revenue | AOV |
|---|---:|---:|---:|---:|---:|---:|
| North America | $8,231,281 | 34.7% | 17.9% | 21.5% | 1.0% | $292 |
| Europe | $6,626,011 | 28.0% | 17.0% | **23.4%** | 1.2% | $299 |
| APAC | $5,498,513 | 23.2% | **19.7%** | 15.9% | 1.6% | $280 |
| LATAM | $1,939,939 | 8.2% | **22.8%** | **11.2%** | **2.7%** | $272 |
| MEA | $1,387,971 | 5.9% | 15.4% | 17.1% | 2.3% | $279 |

**Why it matters.** LATAM is the fastest-growing region at the lowest margin, and the cause is mechanical:
shipping costs 2.7% of revenue against 1.0% in North America on a lower AOV. Growing LATAM without fixing
fulfilment simply scales a low-margin business.

Europe is the counter-example: highest margin, steady growth, no fulfilment penalty.

---

## Finding 8 — Operational leakage: returns and loss-making lines

| Category | Return rate | Returned value | Reverse logistics |
|---|---:|---:|---:|
| Apparel & Footwear | **12.55%** | $433,261 | $7,740 |
| Electronics | 7.28% | **$1,061,937** | $5,988 |
| Sports & Outdoors | 6.26% | $172,093 | $2,012 |
| Home & Kitchen | 5.61% | $194,442 | $3,294 |
| Beauty & Personal Care | 3.93% | $62,717 | $1,703 |
| Pet Supplies | 3.37% | $32,072 | $741 |

**Profit bridge, three years**

| Step | Amount | % of gross sales |
|---|---:|---:|
| Gross sales | $32,462,665 | 100.0% |
| Discounts | -$5,851,628 | -18.0% |
| Returns and cancellations | -$2,921,727 | -9.0% |
| **Realised revenue** | **$23,689,310** | 73.0% |
| COGS | -$18,709,286 | -57.6% |
| Shipping | -$372,785 | -1.1% |
| Reverse logistics | -$21,479 | -0.1% |
| **Gross profit** | **$4,584,589** | **19.3%** |

**24,126 order lines (17.6%) are loss-making at order level**, destroying $205,220 of gross profit on
$2.02M of attached revenue. These are concentrated in small, low-value, heavily discounted marketplace
baskets where shipping exceeds the margin earned.

---

## Finding 9 — Cross-sell is a genuine, unexploited lever

Market-basket lift (how much more often two sub-categories appear together than chance predicts):

| Pair | Orders together | Support | Lift |
|---|---:|---:|---:|
| Cat Supplies + Pet Food | 927 | 1.13% | **11.42x** |
| Dog Supplies + Pet Health | 670 | 0.82% | **10.03x** |
| Cycling + Outdoor Gear | 1,135 | 1.38% | **10.01x** |
| Dog Supplies + Pet Food | 757 | 0.92% | 8.92x |
| Outdoor Gear + Team Sports | 764 | 0.93% | 7.14x |
| Makeup + Skincare | 2,362 | 2.88% | 6.40x |
| Cookware + Small Appliances | 1,577 | 1.92% | 6.03x |
| Activewear + Footwear | 1,295 | 1.58% | 3.42x |

**Why it matters.** Bundling is cheap margin: it raises AOV with no acquisition cost, and lifts AOV, which
is exactly the metric that has been flat for three years.

---

## What this means for the plan

| Priority | Action | Quantified effect |
|---|---|---|
| 1 | Cap promotional depth at 25% outside a controlled clearance process | ~$0.10M annual gross profit |
| 2 | Re-price or restructure Marketplace | ~$67K annual gross profit |
| 3 | Reactivate the $5.57M at-risk base | ~$0.47M annual revenue, ~$50K net GP |
| 4 | Fix LATAM fulfilment before scaling | ~$40K annual gross profit |
| 5 | Reallocate media from Marketplace to App | ~$0.13M annual gross profit |

Full detail, assumptions and owners: [`reports/Business Recommendations.md`](../reports/Business%20Recommendations.md).

---

## Appendix — controls and reconciliation

| Control | Result |
|---|---|
| Raw lines → clean lines | 140,334 → 137,240 (**-3,094, -2.20%**) |
| Duplicate order lines remaining | **0** |
| Unresolved foreign keys | **0** |
| Revenue reconciliation | Discounts fully explained; variance attributable to removed duplicates |
| SQL vs DAX revenue (FY2025) | $9,573,165 in both |
| Status values outside the controlled list | **0** |

Every figure in this report can be reproduced by running `python scripts/02_run_sql.py` and
`python scripts/03_analysis_summary.py` against the committed dataset.
