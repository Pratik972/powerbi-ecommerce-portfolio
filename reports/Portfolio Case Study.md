# Portfolio Case Study: Power E-commerce Analytics

How I built this project, what I got wrong on the way, and what I would do differently.

---

## The situation I set up

NorthPeak Commerce is a made-up retailer: 405 SKUs, six categories, three channels across
15 countries, roughly $9.6M of revenue a year. I invented it because I wanted a business
with the problems real ones have, and I could not put an employer's data on GitHub.

The problems I wrote into it are the ones I meet at work. Revenue has three different
meanings depending on who you ask. Nothing is attributed to profit, only to sales.
Customers are counted as "active" by two teams with two definitions. And the monthly pack is
assembled by hand from four CSV exports, so the first week of every month goes on
reconciliation instead of explanation.

## What I set out to build

One governed analytics product that answers six questions: is growth real, which categories
create profit, how much growth comes from new customers, where margin leaks, who the
valuable customers are, and which regions deserve investment. Then price the answers, so
each finding could be argued on money rather than opinion.

## How it went

**I started with definitions, not queries.** The first file in the repo is a requirements
document and a KPI glossary, and I wrote them before touching the data. It felt like
overhead at the time and it turned out to be the most useful thing in the project:
"revenue" now has one formula, one grain and one owner, and the report and the SQL cannot
drift apart without someone noticing.

**Then I audited the extracts.** 140,334 raw order lines. Deleting duplicates is easy; the
part that took thought was the 40 orders belonging to customers who do not exist in the
CRM. Dropping them would have quietly removed revenue, so they go to an unknown member and
the deletion stays visible and countable.

**Modelling at line grain was a decision I re-made twice.** Order grain is smaller and
prettier, but returns, shipping allocation and margin all need the line, and a second fact
table would have doubled the work. Line grain plus `DISTINCTCOUNT(OrderID)` for order
measures solved both.

**I did the analysis in SQL, not in the report.** RFM scoring, cohort month-index maths,
ABC classification, the profit bridge and market-basket lift all live in scripts. Doing it
in DAX would have been faster to demo and much slower on 137K rows, and it would have put
the analysis somewhere nobody can review it.

**The dashboard came last**, built on the same definitions as the SQL. The first version
double-counted cancellations because I filtered on status in the visual instead of in the
measure, which is exactly the mistake the glossary exists to prevent.

## What came out

| Result | Evidence |
|---|---|
| One revenue definition, reconciled across layers | $9,573,165 from both SQL and DAX |
| Data quality proven rather than asserted | 140,334 to 137,240 lines, 0 duplicates, 0 orphan keys, variance itemised |
| Growth explained | 34.3% to 18.3%, carried by customers (+16.2%) not value (+1.9%) |
| Margin located | 18.0% of gross sales lost to discount, 11.0% of net sales to returns, 17.6% of lines loss-making |
| Customers segmented | 10 RFM segments, $5.57M of revenue sitting in at-risk segments |
| Recommendations priced | ~$393K annual gross profit across five initiatives, ~21% of FY2025 GP |

The recommendation I would actually defend in a room is the first one. Capping discount
depth at 25% costs revenue on purpose and still adds about $102K of gross profit, because
the bands above 25% earn 6.7% between them and anything above 40% loses money on every
order.

## What I would do differently

- **Put the quality gate in the pipeline, not in the analysis.** Half the cleaning logic
  exists because I found the defect late, by reading a report that looked wrong.
- **Model marketing spend by acquisition channel.** Spend lands at region level, so CAC is
  a blend and the channel-quality question stays half-answered.
- **Write the "active customer" definition on day one.** Two definitions were in circulation
  and resolving it late cost a day of rework across three measures.
- **Stop polishing the theme before the measures were right.** Third restyle of the report
  and the first two were wasted on a model I then changed.

## What this project taught me

The technical part was maybe 40% of the effort. The rest was deciding what to measure,
arguing with myself about definitions, proving the numbers were right, and cutting the
findings down to something a person could act on. The artefact that carries the most weight
is not the dashboard; it is the reconciliation table and the KPI glossary, because they are
what make the dashboard trustworthy.

If you want to talk through any part of it, the interesting files are
`sql/01_data_cleaning.sql` (the assertion pack), `sql/04_rfm_segmentation.sql` (quintiles
and segment migration) and `powerbi/dax_measures.md` (retention and time intelligence).
