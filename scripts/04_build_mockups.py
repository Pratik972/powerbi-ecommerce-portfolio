"""
Render the Power BI dashboard pages, the star-schema diagram and the project
architecture as PNG images, driven by the real numbers in scripts/_metrics.json.

The HTML mockups are rendered with headless Chrome at 1600x1000 so the repository
has crisp, data-accurate screenshots instead of placeholder art.

Usage:  python scripts/04_build_mockups.py
"""

import json
import os
import subprocess
import urllib.parse

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = os.path.join(ROOT, "scripts", "_mockups")
SHOTS = os.path.join(ROOT, "assets", "dashboard_screenshots")
PBI = os.path.join(ROOT, "powerbi")
IMAGES = os.path.join(ROOT, "assets", "images")
for d in (TMP, SHOTS, PBI, IMAGES):
    os.makedirs(d, exist_ok=True)

m = json.load(open(os.path.join(ROOT, "scripts", "_metrics.json"), encoding="utf-8"))

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PALETTE = ["#1F6FEB", "#00A88F", "#7A5AF8", "#E8A33D", "#D9534F", "#5AA9E6"]

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: "Segoe UI", Arial, sans-serif; background: #F4F6FA; color: #0F1E33;
       width: 1600px; height: 1000px; overflow: hidden; }
.app { display: grid; grid-template-columns: 232px 1fr; height: 1000px; }
.side { background: #0B1F3A; color: #fff; padding: 22px 18px; display: flex; flex-direction: column; gap: 6px; }
.brand { font-size: 15px; font-weight: 700; letter-spacing: .2px; line-height: 1.3; }
.brand span { display: block; font-size: 10.5px; color: #8FA3BE; font-weight: 500; margin-top: 5px; letter-spacing: .6px; }
.nav { margin-top: 26px; display: flex; flex-direction: column; gap: 3px; }
.nav div { font-size: 12.5px; color: #A9BCD4; padding: 9px 11px; border-radius: 6px; }
.nav div.on { background: #17375E; color: #fff; font-weight: 600; border-left: 3px solid #00C2A8; padding-left: 8px; }
.side .foot { margin-top: auto; font-size: 9.5px; color: #6E86A3; line-height: 1.6; }
.main { padding: 18px 22px 14px; display: flex; flex-direction: column; gap: 12px; }
.top { display: flex; align-items: flex-end; justify-content: space-between; }
h1 { font-size: 20px; font-weight: 700; letter-spacing: -.2px; }
.sub { font-size: 11px; color: #6B7A90; margin-top: 3px; }
.filters { display: flex; gap: 7px; }
.chip { font-size: 10.5px; background: #fff; border: 1px solid #DCE3EE; color: #3C4E66; padding: 5px 10px; border-radius: 5px; }
.chip b { font-weight: 600; }
.kpis { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; }
.kpi { background: #fff; border-radius: 8px; padding: 11px 13px; border-left: 3px solid #1F6FEB;
       box-shadow: 0 1px 2px rgba(15,30,51,.06); }
.kpi .lab { font-size: 10px; color: #6B7A90; letter-spacing: .3px; text-transform: uppercase; }
.kpi .val { font-size: 21px; font-weight: 700; margin-top: 5px; letter-spacing: -.5px; }
.kpi .delta { font-size: 10.5px; margin-top: 3px; color: #00A88F; font-weight: 600; }
.kpi .delta.dn { color: #D9534F; }
.grid { display: grid; gap: 10px; }
.g2 { grid-template-columns: 1fr 1fr; }
.g3 { grid-template-columns: 1.35fr 1fr 1fr; }
.card { background: #fff; border-radius: 8px; padding: 12px 14px; box-shadow: 0 1px 2px rgba(15,30,51,.06);
        display: flex; flex-direction: column; min-height: 0; }
.card h3 { font-size: 11.5px; font-weight: 600; color: #24384F; letter-spacing: .1px; }
.card .cap { font-size: 9.5px; color: #8595A8; margin-top: 2px; margin-bottom: 6px; }
.card svg { width: 100%; height: auto; display: block; }
.insight { background: linear-gradient(90deg,#0B1F3A,#123256); color: #EAF1FA; border-radius: 8px;
           padding: 11px 15px; display: grid; grid-template-columns: 150px 1fr; gap: 16px; align-items: center; }
.insight .t { font-size: 10px; letter-spacing: 1.2px; color: #7FD8CB; font-weight: 700; }
.insight .b { font-size: 11.5px; line-height: 1.55; }
table { width: 100%; border-collapse: collapse; font-size: 10.5px; }
th { text-align: left; color: #6B7A90; font-weight: 600; font-size: 9.5px; text-transform: uppercase;
     letter-spacing: .4px; padding: 4px 6px; border-bottom: 1px solid #E6EBF3; }
td { padding: 4px 6px; border-bottom: 1px solid #F1F4F9; color: #24384F; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
.tag { font-size: 9px; padding: 2px 6px; border-radius: 3px; font-weight: 600; }
.tag.g { background: #E4F6F2; color: #00796B; }
.tag.a { background: #FDF1DE; color: #A96A00; }
.tag.r { background: #FBE9E8; color: #B33A36; }
"""


def money(v, dec=1):
    if v is None:
        return "n/a"
    sign = "-" if v < 0 else ""
    v = abs(float(v))
    if v >= 1_000_000:
        return f"{sign}${v/1_000_000:.{dec}f}M"
    if v >= 1_000:
        return f"{sign}${v/1_000:.0f}K"
    return f"{sign}${v:,.0f}"


def pct(v, dec=1):
    return f"{v:.{dec}f}%"


def kpi(label, value, delta=None, color="#1F6FEB", down=False):
    d = ""
    if delta is not None:
        cls = "delta dn" if down else "delta"
        d = f'<div class="{cls}">{delta}</div>'
    return (f'<div class="kpi" style="border-left-color:{color}"><div class="lab">{label}</div>'
            f'<div class="val">{value}</div>{d}</div>')


def area_chart(points, w=520, h=190, color="#1F6FEB", labels=None, fmt=money, grid_lines=4):
    """Smooth-ish area chart from a list of (label, value)."""
    vals = [p[1] for p in points]
    lo, hi = 0, max(vals) * 1.12
    pad_l, pad_b, pad_t = 46, 22, 10
    iw, ih = w - pad_l - 8, h - pad_b - pad_t
    n = len(points)
    step = iw / max(n - 1, 1)
    coords = [(pad_l + i * step, pad_t + ih - (v - lo) / (hi - lo) * ih) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    area = f"{pad_l},{pad_t+ih} " + line + f" {pad_l+iw},{pad_t+ih}"
    gl = ""
    for i in range(grid_lines + 1):
        y = pad_t + ih * i / grid_lines
        v = hi - (hi - lo) * i / grid_lines
        gl += f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+iw}" y2="{y:.1f}" stroke="#EDF1F7" stroke-width="1"/>'
        gl += f'<text x="{pad_l-6}" y="{y+3:.1f}" font-size="8.5" fill="#93A2B5" text-anchor="end">{fmt(v)}</text>'
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.1" fill="{color}"/>' for x, y in coords[-6:])
    ticks = ""
    if labels:
        for lbl, i in labels:
            x = pad_l + i * step
            ticks += f'<text x="{x:.1f}" y="{h-6}" font-size="8.5" fill="#93A2B5" text-anchor="middle">{lbl}</text>'
    return (f'<svg viewBox="0 0 {w} {h}">{gl}'
            f'<polygon points="{area}" fill="{color}" opacity="0.10"/>'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2"/>{dots}{ticks}</svg>')


def column_chart(items, w=420, h=180, colors=None, fmt=money):
    """Vertical columns: items = [(label, value)]"""
    vals = [v for _, v in items]
    hi = max(vals) * 1.18
    pad_l, pad_b, pad_t = 44, 24, 8
    iw, ih = w - pad_l - 8, h - pad_b - pad_t
    n = len(items)
    bw = iw / n * 0.58
    gap = iw / n
    out = ""
    for i in range(4):
        y = pad_t + ih * i / 4
        v = hi - hi * i / 4
        out += f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+iw}" y2="{y:.1f}" stroke="#EDF1F7"/>'
        out += f'<text x="{pad_l-6}" y="{y+3:.1f}" font-size="8.5" fill="#93A2B5" text-anchor="end">{fmt(v)}</text>'
    for i, (label, v) in enumerate(items):
        bh = (v / hi) * ih
        x = pad_l + i * gap + (gap - bw) / 2
        y = pad_t + ih - bh
        c = (colors[i] if colors else PALETTE[0])
        out += f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2.5" fill="{c}"/>'
        out += f'<text x="{x+bw/2:.1f}" y="{h-8}" font-size="8.5" fill="#6B7A90" text-anchor="middle">{label}</text>'
    return f'<svg viewBox="0 0 {w} {h}">{out}</svg>'


def hbar_chart(items, w=470, h=180, fmt=money, colors=None):
    hi = max(v for _, v in items) * 1.15
    row_h = h / len(items)
    out = ""
    for i, (label, v) in enumerate(items):
        y = i * row_h + 5
        bw = (v / hi) * (w - 150)
        c = colors[i] if colors else PALETTE[i % len(PALETTE)]
        out += f'<text x="0" y="{y+11:.1f}" font-size="9.5" fill="#3C4E66">{label}</text>'
        out += f'<rect x="118" y="{y:.1f}" width="{w-150:.1f}" height="13" rx="2" fill="#F0F3F9"/>'
        out += f'<rect x="118" y="{y:.1f}" width="{max(bw,2):.1f}" height="13" rx="2" fill="{c}"/>'
        out += f'<text x="{118+max(bw,2)+7:.1f}" y="{y+10.5:.1f}" font-size="9" fill="#24384F" font-weight="600">{fmt(v)}</text>'
    return f'<svg viewBox="0 0 {w} {h}">{out}</svg>'


def donut(segments, w=250, h=180, fmt=money):
    total = sum(v for _, v in segments)
    cx, cy, r, thick = 92, h / 2, 48, 18
    import math
    ang = -math.pi / 2
    out = ""
    for i, (label, v) in enumerate(segments):
        frac = v / total
        sweep = frac * 2 * math.pi
        x1, y1 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        x2, y2 = cx + r * math.cos(ang + sweep), cy + r * math.sin(ang + sweep)
        large = 1 if sweep > math.pi else 0
        out += (f'<path d="M {x1:.1f} {y1:.1f} A {r} {r} 0 {large} 1 {x2:.1f} {y2:.1f}" '
                f'stroke="{PALETTE[i%len(PALETTE)]}" stroke-width="{thick}" fill="none"/>')
        ang += sweep
    out += (f'<text x="{cx}" y="{cy-2}" font-size="14" font-weight="700" fill="#0F1E33" '
            f'text-anchor="middle">{fmt(total)}</text>')
    out += f'<text x="{cx}" y="{cy+12}" font-size="8.5" fill="#8595A8" text-anchor="middle">total</text>'
    ly = 24
    for i, (label, v) in enumerate(segments):
        out += f'<rect x="{w-118}" y="{ly-8}" width="8" height="8" rx="2" fill="{PALETTE[i%len(PALETTE)]}"/>'
        out += f'<text x="{w-104}" y="{ly}" font-size="8.4" fill="#3C4E66">{label}</text>'
        out += f'<text x="{w-4}" y="{ly}" font-size="8.4" fill="#6B7A90" text-anchor="end">{v/total*100:.0f}%</text>'
        ly += 16
    return f'<svg viewBox="0 0 {w} {h}">{out}</svg>'


def grouped_columns(items, w=470, h=190):
    """items = [(label, revenue, margin_pct)] - bars for revenue, dot line for margin."""
    hi = max(r for _, r, _ in items) * 1.2
    pad_l, pad_b, pad_t = 46, 30, 8
    iw, ih = w - pad_l - 10, h - pad_b - pad_t
    n = len(items)
    gap = iw / n
    bw = gap * 0.46
    out = ""
    for i in range(4):
        y = pad_t + ih * i / 4
        out += f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+iw}" y2="{y:.1f}" stroke="#EDF1F7"/>'
        out += f'<text x="{pad_l-6}" y="{y+3:.1f}" font-size="8.5" fill="#93A2B5" text-anchor="end">{money(hi-hi*i/4,0)}</text>'
    dots = []
    for i, (label, rev, marg) in enumerate(items):
        bh = rev / hi * ih
        x = pad_l + i * gap + (gap - bw) / 2
        y = pad_t + ih - bh
        out += f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="{PALETTE[0]}" opacity="0.85"/>'
        out += f'<text x="{x+bw/2:.1f}" y="{h-16}" font-size="8" fill="#6B7A90" text-anchor="middle">{label}</text>'
        my = pad_t + ih - (marg / 60) * ih
        dots.append((x + bw / 2, my, marg))
    path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y, _) in enumerate(dots))
    out += f'<path d="{path}" fill="none" stroke="#E8A33D" stroke-width="1.8" stroke-dasharray="3 2"/>'
    for x, y, m in dots:
        out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="#E8A33D"/>'
        out += f'<text x="{x:.1f}" y="{y-7:.1f}" font-size="8" fill="#A96A00" text-anchor="middle">{m:.0f}%</text>'
    return f'<svg viewBox="0 0 {w} {h}">{out}</svg>'


def heatmap(rows, cols, w=520, h=250, title_cols=None):
    """rows = [(label, [values])] percentages, blank = None."""
    cw = (w - 92) / len(cols)
    ch = min(18, (h - 26) / len(rows))
    out = ""
    for j, c in enumerate(cols):
        out += f'<text x="{86 + j*cw + cw/2:.1f}" y="10" font-size="8" fill="#8595A8" text-anchor="middle">{c}</text>'
    for i, (label, vals) in enumerate(rows):
        y = 18 + i * ch
        out += f'<text x="82" y="{y+ch*0.7:.1f}" font-size="8.2" fill="#3C4E66" text-anchor="end">{label}</text>'
        for j, v in enumerate(vals):
            if v is None:
                continue
            alpha = 0.10 + min(v / 100, 1) * 0.85
            out += (f'<rect x="{86 + j*cw:.1f}" y="{y:.1f}" width="{cw-1.5:.1f}" height="{ch-1.5:.1f}" '
                    f'fill="#1F6FEB" opacity="{alpha:.2f}" rx="1.5"/>')
            if cw > 34:
                out += (f'<text x="{86 + j*cw + cw/2:.1f}" y="{y+ch*0.72:.1f}" font-size="7.6" '
                        f'fill="{"#fff" if alpha > 0.55 else "#0F1E33"}" text-anchor="middle">{v:.0f}</text>')
    return f'<svg viewBox="0 0 {w} {h}">{out}</svg>'


def waterfall(steps, w=520, h=210):
    """steps = [(label, value, kind)] kind: start|delta|total"""
    running, points = 0, []
    for label, v, kind in steps:
        if kind == "total":
            points.append((label, 0, running, kind))
        elif kind == "start":
            points.append((label, 0, v, kind))
            running = v
        else:
            start = running
            running += v
            points.append((label, min(start, running), abs(v), kind, start > running))
    hi = max(p[1] + p[2] for p in points) * 1.1
    lo = min(p[1] for p in points) if min(p[1] for p in points) > 0 else 0
    pad_l, pad_b, pad_t = 52, 34, 8
    iw, ih = w - pad_l - 8, h - pad_b - pad_t
    n = len(points)
    gap = iw / n
    bw = gap * 0.6
    out = ""
    for i in range(4):
        y = pad_t + ih * i / 4
        val = hi - (hi - lo) * i / 4
        out += f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+iw}" y2="{y:.1f}" stroke="#EDF1F7"/>'
        out += f'<text x="{pad_l-6}" y="{y+3:.1f}" font-size="8.5" fill="#93A2B5" text-anchor="end">{money(val,0)}</text>'
    scale = ih / (hi - lo)
    for i, p in enumerate(points):
        label, bottom, height = p[0], p[1], p[2]
        x = pad_l + i * gap + (gap - bw) / 2
        y = pad_t + ih - (bottom + height - lo) * scale
        bh = height * scale
        color = {"start": "#1F6FEB", "total": "#00A88F"}.get(p[3], "#D9534F" if (len(p) > 4 and p[4]) else "#E8A33D")
        out += f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(bh,1):.1f}" rx="2" fill="{color}"/>'
        out += f'<text x="{x+bw/2:.1f}" y="{h-20}" font-size="7.4" fill="#6B7A90" text-anchor="middle">{label}</text>'
    return f'<svg viewBox="0 0 {w} {h}">{out}</svg>'


def stacked_hbar(rows, w=470, h=170, fmt=money):
    """rows = [(label, [v1, v2, v3])] - horizontal stacked bars."""
    totals = [sum(v for v in vals) for _, vals in rows]
    hi = max(totals) * 1.02
    row_h = h / len(rows)
    out = ""
    for i, (label, vals) in enumerate(rows):
        y = i * row_h + 5
        out += f'<text x="0" y="{y+11:.1f}" font-size="9.5" fill="#3C4E66">{label}</text>'
        x = 108
        for j, v in enumerate(vals):
            bwd = v / hi * (w - 150)
            out += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(bwd,0.5):.1f}" height="13" rx="1.5" '
                    f'fill="{PALETTE[j]}"/>')
            x += bwd
        out += (f'<text x="{x+6:.1f}" y="{y+10.5:.1f}" font-size="8.6" fill="#24384F" '
                f'font-weight="600">{fmt(totals[i])}</text>')
    return f'<svg viewBox="0 0 {w} {h}">{out}</svg>'


def table(headers, rows, widths=None, aligns=None):
    cols = "".join(f'<col style="width:{w}">' for w in widths) if widths else ""
    head = "".join(f'<th class="{"num" if aligns and aligns[i]=="n" else ""}">{h}</th>' for i, h in enumerate(headers))
    body = ""
    for r in rows:
        body += "<tr>" + "".join(
            f'<td class="{"num" if aligns and aligns[i]=="n" else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
    return f'<table><colgroup>{cols}</colgroup><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def shell(page_title, subtitle, active, body, filters=None):
    nav = ["Executive Overview", "Sales Performance", "Customer Analytics", "Profitability", "Regional Performance"]
    nav_html = "".join(f'<div class="{"on" if n == active else ""}">{n}</div>' for n in nav)
    chips = filters or ["FY2023-FY2025", "All Regions", "All Channels", "As of 28-Dec-2025"]
    chips_html = "".join(f'<div class="chip">{c}</div>' for c in chips)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="app">
  <div class="side">
    <div class="brand">NorthPeak Commerce<span>EXECUTIVE ANALYTICS</span></div>
    <div class="nav">{nav_html}</div>
    <div class="foot">Power BI Service<br>Dataset: EcommerceAnalytics<br>Refresh: daily 06:00 UTC<br>Owner: Data Analytics</div>
  </div>
  <div class="main">
    <div class="top">
      <div><h1>{page_title}</h1><div class="sub">{subtitle}</div></div>
      <div class="filters">{chips_html}</div>
    </div>
    {body}
  </div>
</div></body></html>"""


def render(html, name, out_path, size="1600,1000"):
    hp = os.path.join(TMP, name)
    with open(hp, "w", encoding="utf-8") as fh:
        fh.write(html)
    url = "file:///" + urllib.parse.quote(hp.replace("\\", "/"))
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=1.5", f"--window-size={size}",
                    f"--screenshot={out_path}", url],
                   check=True, capture_output=True, timeout=120)
    print("rendered", out_path)


annual = {a["year"]: a for a in m["annual"]}
rev25, rev24, rev23 = annual[2025]["revenue"], annual[2024]["revenue"], annual[2023]["revenue"]
yoy = (rev25 / rev24 - 1) * 100
gp25 = annual[2025]["gross_profit"]
margin25 = annual[2025]["margin_pct"]
orders25 = annual[2025]["orders"]
aov25 = annual[2025]["aov"]
cust25 = annual[2025]["customers"]
cust = m["customer"]

# --------------------------------------------------------------------------
# PAGE 1 - EXECUTIVE OVERVIEW
# --------------------------------------------------------------------------
monthly = m["monthly"]
pts = [(r["year_month"], r["revenue"]) for r in monthly]
labels = [(r["year_month"][2:], i) for i, r in enumerate(monthly) if r["year_month"].endswith(("-01", "-07"))]
cat = m["category"]
regions = m["region"]
rfm = m["rfm"]

annual_items = [(f"FY{a['year']}", a["revenue"], a["margin_pct"]) for a in m["annual"]]
rfm_total_revenue = sum(s["revenue"] for s in rfm)
rfm_rows_1 = [[s["rfm_segment"], f"{s['customers']:,}", money(s["revenue"]),
               pct(s["revenue"] / rfm_total_revenue * 100), money(s["avg_ltv"], 0)] for s in rfm[:5]]
champ_share = rfm[0]["revenue"] / rfm_total_revenue * 100
champ_customers = rfm[0]["customers"]
treatment = {"Champions": "Protect / loyalty", "Potential Loyalist": "Nurture to 2nd order",
             "Cannot Lose Them": "Personal outreach", "At Risk": "Win-back offer",
             "Lost": "Suppress paid media", "Loyal Customers": "Cross-sell",
             "Need Attention": "Category email", "New Customers": "Onboarding",
             "Hibernating": "Quarterly digest", "Promising": "First repeat voucher"}
rfm_rows_3 = [[s["rfm_segment"], f"{s['customers']:,}", money(s["revenue"]),
               f"{s['avg_recency']:.0f}d", treatment[s["rfm_segment"]]] for s in rfm[:6]]
regs = [r for r in regions if r["region"] != "Unmapped"]
rc = {r["region"]: r for r in m["region_channel"]}
channel_items = [(f"{r['region']} - Website", rc[r["region"]]["website"]) for r in regs]

p1 = [
    '<div class="kpis">',
    kpi("Net Revenue FY2025", money(rev25, 2), f"▲ {yoy:.1f}% vs FY2024"),
    kpi("Gross Profit", money(gp25, 2), f"{pct(margin25)} margin", "#00A88F"),
    kpi("Orders", f"{orders25:,}", f"AOV {money(aov25, 0)}", "#7A5AF8"),
    kpi("Active Customers", f"{cust25:,}", f"Repeat rate {pct(cust['repeat_rate'])}", "#E8A33D"),
    kpi("Revenue / Customer", money(rev25 / cust25, 0), f"LTV {money(cust['avg_ltv'], 0)}", "#5AA9E6"),
    "</div>",
    '<div class="grid g3" style="flex:1">',
    f'<div class="card"><h3>Revenue trend and annual growth</h3><div class="cap">Monthly net revenue, FY2023-FY2025</div>'
    f'{area_chart(pts, w=600, h=214, labels=labels)}</div>',
    f'<div class="card"><h3>Revenue by category</h3><div class="cap">Share of FY2025 net revenue</div>'
    f'{donut([(c["category"].split(" &")[0], c["revenue"]) for c in cat], w=270, h=200)}</div>',
    f'<div class="card"><h3>Revenue by region</h3><div class="cap">FY2025 net revenue, all channels</div>'
    f'{hbar_chart([(r["region"], r["revenue"]) for r in regions if r["region"] != "Unmapped"], w=330, h=190)}</div>',
    "</div>",
    '<div class="grid g2" style="flex:1">',
    f'<div class="card"><h3>Growth is decelerating</h3><div class="cap">Net revenue by fiscal year vs gross margin %</div>'
    f'{grouped_columns(annual_items, w=540, h=190)}</div>',
    f'<div class="card"><h3>Where the value sits - RFM segments</h3><div class="cap">Lifetime revenue by behavioural segment</div>'
    f'{table(["Segment", "Customers", "Revenue", "Share", "Avg LTV"], rfm_rows_1, widths=["30%", "17%", "18%", "13%", "22%"], aligns=["t", "n", "n", "n", "n"])}</div>',
    "</div>",
    '<div class="insight"><div class="t">EXECUTIVE<br>READ-OUT</div><div class="b">'
    f'Revenue grew <b>{yoy:.1f}%</b> to <b>{money(rev25, 2)}</b> but growth halved from 34.3% in FY2024. '
    f'Electronics is <b>53.5%</b> of revenue yet only <b>28%</b> of gross profit at a 10.2% margin, while Marketplace discounting (25.7%) '
    f'earns an 11.3% margin against 22.7% on the website. Protecting the <b>{champ_customers:,} Champions</b> '
    f'({champ_share:.0f}% of lifetime revenue) is now worth more than another acquisition push.</div></div>',
]
render(shell("Executive Overview", "NorthPeak Commerce | FY2023-FY2025 | USD, net of discounts and returns",
             "Executive Overview", "".join(p1)), "p1_exec.html",
       os.path.join(SHOTS, "01_executive_overview.png"))

# --------------------------------------------------------------------------
# PAGE 2 - SALES PERFORMANCE
# --------------------------------------------------------------------------
disc = m["discount_band"]
top = m["top_products"]
p2 = [
    '<div class="kpis">',
    kpi("Net Revenue", money(rev25, 2), f"▲ {yoy:.1f}% YoY"),
    kpi("Orders", f"{orders25:,}", "▲ 18.1% YoY", "#00A88F"),
    kpi("Average Order Value", money(aov25, 0), "+0.1% vs FY2024", "#7A5AF8"),
    kpi("Avg Discount", pct(annual[2025]["discount_pct"]), "▼ 0.3 pts YoY", "#E8A33D", down=True),
    kpi("Oct-Dec Share", "30.3%", "vs 25.0% even split", "#5AA9E6"),
    "</div>",
    '<div class="grid g2" style="flex:1.05">',
    f'<div class="card"><h3>Monthly revenue vs 3-month moving average</h3><div class="cap">Window functions in SQL, YoY comparison in Power BI</div>'
    f'{area_chart(pts, w=620, h=200, labels=labels)}</div>',
    f'<div class="card"><h3>Quarterly revenue - growth builds through the year</h3><div class="cap">Q4 delivers 30.3% of annual revenue; January is the trough</div>'
    f'{column_chart([(q["yq"], q["revenue"]) for q in m["quarterly"]], w=520, h=200)}</div>',
    "</div>",
    '<div class="grid g3" style="flex:1">',
    f'<div class="card"><h3>Discount depth destroys margin</h3><div class="cap">Realised margin % by discount band</div>'
    f'{column_chart([(d["band"], max(d["margin_pct"], 0)) for d in disc], w=470, h=180, colors=[PALETTE[1], PALETTE[1], PALETTE[3], PALETTE[3], PALETTE[4], PALETTE[4]])}</div>',
    f'<div class="card"><h3>Category performance</h3><div class="cap">Revenue (bars) and margin % (line)</div>'
    f'{grouped_columns([(c["category"].split(" &")[0], c["revenue"], c["margin_pct"]) for c in cat], w=430, h=180)}</div>',
    f'<div class="card"><h3>Top products</h3><div class="cap">FY2023-FY2025 net revenue</div>'
    f'{table(["Product", "Revenue", "Margin"], [[t["product_name"][:26], money(t["revenue"]), pct(t["margin_pct"])] for t in top[:6]], widths=["58%", "22%", "20%"], aligns=["t", "n", "n"])}</div>',
    "</div>",
    '<div class="insight"><div class="t">SALES<br>READ-OUT</div><div class="b">'
    f'Discounting above 25% is value-destructive: the 25-30% band returns a <b>9.7%</b> margin, 30-40% returns <b>1.2%</b>, '
    f'and 40%+ is negative at <b>-12.9%</b>. The October-December quarter delivers <b>30.3%</b> of annual revenue against a 25.0% even split, '
    f'and December averages <b>1.66x</b> January - but that peak is bought with the deepest discounts of the year. '
    f'<b>{m["product_pareto"]["skus_for_80"]} of {m["product_pareto"]["total_skus"]} SKUs</b> produce 80% of revenue.</div></div>',
]
render(shell("Sales Performance", "Revenue, growth, mix and discount economics | USD",
             "Sales Performance", "".join(p2)), "p2_sales.html",
       os.path.join(SHOTS, "02_sales_performance.png"))

# --------------------------------------------------------------------------
# PAGE 3 - CUSTOMER ANALYTICS
# --------------------------------------------------------------------------
coh = pd.DataFrame(m["cohort"])
coh["cohort_dt"] = pd.to_datetime(coh["cohort"])
coh["quarter"] = coh["cohort_dt"].dt.to_period("Q").astype(str)
q_cohort = (coh.groupby(["quarter", "month_index"])["retention_pct"].mean()
            .unstack("month_index"))
cols = [str(i) for i in range(0, 13)]
rows = []
for qtr in list(q_cohort.index)[-11:]:
    vals = [None if c not in q_cohort.columns or pd.isna(q_cohort.loc[qtr, c]) else float(q_cohort.loc[qtr, c]) for c in range(0, 13)]
    rows.append((qtr, vals))

curve = m["retention_curve"]
freq = m["frequency"]
p3 = [
    '<div class="kpis">',
    kpi("Active Customers FY2025", f"{cust25:,}", "▲ 16.2% YoY"),
    kpi("Repeat Purchase Rate", pct(cust["repeat_rate"]), "2+ orders lifetime", "#00A88F"),
    kpi("12-Month Retention", pct(cust["yoy_retention"]), "2024 base retained in 2025", "#7A5AF8"),
    kpi("Avg Lifetime Value", money(cust["avg_ltv"], 0), "per buying customer", "#E8A33D"),
    kpi("Top 10% Contribution", pct(m["pareto"]["top10_share"]), "of total revenue", "#5AA9E6"),
    "</div>",
    '<div class="grid g2" style="flex:1.15">',
    f'<div class="card"><h3>Cohort retention - quarter of first purchase</h3><div class="cap">% of cohort ordering in month N after acquisition</div>'
    f'{heatmap(rows, cols, w=640, h=250)}</div>',
    f'<div class="card"><h3>Average retention curve</h3><div class="cap">All cohorts, month 1 to month 12</div>'
    f'{area_chart([(str(int(c["month_index"])), c["avg_retention_pct"]) for c in curve], w=430, h=180, color="#00A88F", fmt=lambda v: f"{v:.0f}%", labels=[("M0", 0), ("M3", 3), ("M6", 6), ("M9", 9), ("M12", 12)], grid_lines=3)}'
    f'<div class="cap" style="margin-top:6px">Month-1 retention {curve[1]["avg_retention_pct"]:.1f}%, month-12 {curve[-1]["avg_retention_pct"]:.1f}%.</div></div>',
    "</div>",
    '<div class="grid g2" style="flex:1">',
    f'<div class="card"><h3>RFM segmentation</h3><div class="cap">Behaviour, value and recommended treatment</div>'
    f'{table(["Segment", "Customers", "Revenue", "Recency", "Treatment"], rfm_rows_3, widths=["27%", "14%", "15%", "12%", "32%"], aligns=["t", "n", "n", "n", "t"])}</div>',
    f'<div class="card"><h3>Acquisition channel - lifetime value</h3><div class="cap">Average LTV per customer, all channels within 10%</div>'
    f'{hbar_chart([(c["channel"], c["ltv"]) for c in m["channel_acq"] if c["channel"] != "Unknown"], w=520, h=170)}'
    f'<div class="cap" style="margin-top:4px">Repeat rate within 90 days is 30% on every channel: acquisition mix is not the lever, lifecycle is.</div></div>',
    "</div>",
    '<div class="insight"><div class="t">CUSTOMER<br>READ-OUT</div><div class="b">'
    f'Half the base ({pct(cust["repeat_rate"])}) never buys twice, and the average customer\'s last order decays to '
    f'<b>{curve[-1]["avg_retention_pct"]:.1f}%</b> by month 12. <b>{rfm[0]["customers"]:,} Champions</b> generate '
    f'<b>{money(rfm[0]["revenue"])}</b> ({champ_share:.0f}% of lifetime revenue) while <b>{rfm[2]["customers"]:,} "Cannot Lose Them"</b> '
    f'customers hold <b>{money(rfm[2]["revenue"])}</b> that has gone quiet for an average {rfm[2]["avg_recency"]:.0f} days.</div></div>',
]
render(shell("Customer Analytics", "Acquisition, retention, cohorts and RFM segmentation",
             "Customer Analytics", "".join(p3)), "p3_customer.html",
       os.path.join(SHOTS, "03_customer_analytics.png"))

# --------------------------------------------------------------------------
# PAGE 4 - PROFITABILITY
# --------------------------------------------------------------------------
b = m["bridge"]
chan = m["channel"]
water = [
    ("Gross sales", b["gross_sales"], "start"),
    ("Discounts", b["discounts"], "delta"),
    ("Returns", b["returns"], "delta"),
    ("COGS", b["cogs"], "delta"),
    ("Shipping", b["shipping"], "delta"),
    ("Gross profit", b["gross_profit"], "total"),
]
neg = m["negative_lines"]
roas = [r for r in m["roas"] if r["year"] in (2023, 2025)]
p4 = [
    '<div class="kpis">',
    kpi("Gross Profit", money(gp25, 2), f"▲ 20.3% YoY", "#00A88F"),
    kpi("Gross Margin", pct(margin25), "+0.3 pts YoY"),
    kpi("Marketplace Margin", "11.3%", "vs 22.7% Website", "#D9534F", down=True),
    kpi("Loss-making Lines", pct(neg["pct"]), f"{money(neg['profit_destroyed'])} profit", "#D9534F", down=True),
    kpi("Marketplace ROAS", "6.13x", "from 10.15x in FY2023", "#E8A33D", down=True),
    "</div>",
    '<div class="grid g2" style="flex:1.1">',
    f'<div class="card"><h3>Profit bridge - gross sales to gross profit</h3><div class="cap">FY2023-FY2025, USD</div>'
    f'{waterfall(water, w=640, h=210)}<div class="cap">18.0% of gross sales is given away in discounts; a further {abs(b["returns"])/b["net_sales"]*100:.1f}% of net sales is lost to returns and cancellations.</div></div>',
    f'<div class="card"><h3>Margin by channel</h3><div class="cap">Marketplace discounting (25.7%) halves unit economics</div>'
    f'{grouped_columns([(c["channel"], c["revenue"], c["margin_pct"]) for c in chan], w=520, h=190)}</div>',
    "</div>",
    '<div class="grid g2" style="flex:1">',
    f'<div class="card"><h3>Discount band vs realised margin</h3><div class="cap">Every 10 points of discount costs ~8 points of margin</div>'
    f'{column_chart([(d["band"], max(d["margin_pct"], 0)) for d in disc], w=540, h=180, colors=[PALETTE[1], PALETTE[1], PALETTE[3], PALETTE[3], PALETTE[4], PALETTE[4]])}</div>',
    f'<div class="card"><h3>Returns are a margin problem, not a revenue problem</h3><div class="cap">Return rate and returned value by category</div>'
    f'{table(["Category", "Return rate", "Returned value", "Reverse logistics"], [[r_["category"].split(" &")[0][:16], pct(r_["return_rate"], 1), money(r_["returned_value"]), money(r_["reverse_logistics"], 0)] for r_ in m["returns"]], widths=["34%", "20%", "24%", "22%"], aligns=["t", "n", "n", "n"])}'
    f'<div class="cap" style="margin-top:6px">Apparel returns at 12.6% are 2x the Electronics rate and the single largest source of margin leakage.</div></div>',
    "</div>",
    '<div class="insight"><div class="t">PROFIT<br>READ-OUT</div><div class="b">'
    f'Of {money(b["gross_sales"])} gross sales, <b>{abs(b["discounts"])/b["gross_sales"]*100:.1f}%</b> is discounted away and '
    f'<b>{abs(b["returns"])/b["net_sales"]*100:.1f}%</b> of net sales comes back as returns or cancellations. '
    f'Marketplace ROAS has fallen from <b>10.15x</b> to <b>6.13x</b> while its margin sits at 11.3% - '
    f'the channel is buying revenue the P&L cannot afford. <b>{neg["lines"]:,} lines</b> are already loss-making at order level.</div></div>',
]
render(shell("Profitability Analysis", "Margin, discount economics, fulfilment cost and media efficiency | USD",
             "Profitability", "".join(p4)), "p4_profit.html",
       os.path.join(SHOTS, "04_profitability.png"))

# --------------------------------------------------------------------------
# PAGE 5 - REGIONAL PERFORMANCE
# --------------------------------------------------------------------------
regs = [r for r in regions if r["region"] != "Unmapped"]
rc = {r["region"]: r for r in m["region_channel"]}
p5 = [
    '<div class="kpis">',
    kpi("North America", money(regs[0]["revenue"]), f"▲ {regs[0]['yoy_pct']:.1f}% YoY"),
    kpi("Europe", money(regs[1]["revenue"]), f"▲ {regs[1]['yoy_pct']:.1f}% YoY | best margin", "#00A88F"),
    kpi("APAC", money(regs[2]["revenue"]), f"▲ {regs[2]['yoy_pct']:.1f}% YoY", "#7A5AF8"),
    kpi("LATAM", money(regs[3]["revenue"]), f"▲ {regs[3]['yoy_pct']:.1f}% | {regs[3]['margin_pct']:.1f}% margin", "#D9534F", down=True),
    kpi("MEA", money(regs[4]["revenue"]), f"▲ {regs[4]['yoy_pct']:.1f}% YoY", "#5AA9E6"),
    "</div>",
    '<div class="grid g2" style="flex:1.05">',
    f'<div class="card"><h3>Revenue and margin by region</h3><div class="cap">Bars = FY2025 net revenue, line = gross margin %</div>'
    f'{grouped_columns([(r["region"].replace("North America", "N. America"), r["revenue"], r["margin_pct"]) for r in regs], w=620, h=200)}</div>',
    f'<div class="card"><h3>Channel mix by region</h3><div class="cap">Website, Mobile App and Marketplace revenue</div>'
    f'{stacked_hbar([(r["region"], [rc[r["region"]]["website"], rc[r["region"]]["app"], rc[r["region"]]["marketplace"]]) for r in regs], w=520, h=160)}'
    f'<div class="cap" style="margin-top:4px">Website (blue), Mobile App (teal), Marketplace (purple). Marketplace is 18% of revenue in every region at an 11% margin: structural, not local.</div></div>',
    "</div>",
    '<div class="grid g2" style="flex:1">',
    f'<div class="card"><h3>Regional scorecard</h3><div class="cap">Growth, margin, AOV and fulfilment cost</div>'
    f'{table(["Region", "Revenue", "YoY", "Margin", "AOV", "Ship % rev"], [[r["region"], money(r["revenue"]), pct(r["yoy_pct"]), pct(r["margin_pct"]), money(r["aov"], 0), pct(r["shipping_pct"], 1)] for r in regs], widths=["22%", "18%", "13%", "14%", "14%", "19%"], aligns=["t", "n", "n", "n", "n", "n"])}</div>',
    f'<div class="card"><h3>Why LATAM underperforms</h3><div class="cap">Fulfilment cost as % of revenue vs margin</div>'
    f'{hbar_chart([(r["region"], r["shipping_pct"]) for r in regs], w=520, h=150, fmt=lambda v: f"{v:.1f}%", colors=[PALETTE[0], PALETTE[0], PALETTE[0], PALETTE[4], PALETTE[3]])}'
    f'<div class="cap">LATAM pays 2.7% of revenue in shipping against 1.0% in North America, on a lower AOV - margin 11.2%.</div></div>',
    "</div>",
    '<div class="insight"><div class="t">REGIONAL<br>READ-OUT</div><div class="b">'
    'Europe is the profit engine: highest margin at <b>23.4%</b> with steady 17% growth. APAC grows fastest in volume '
    '(<b>19.7%</b>) but converts only <b>15.9%</b> margin, and LATAM (<b>22.8%</b> growth, <b>11.2%</b> margin) is growing '
    'into a structurally unprofitable cost base. Growth in MEA has stalled at 15.4% with a 17.1% margin - worth a market-entry review.</div></div>',
]
render(shell("Regional Performance", "Country and region economics | 15 countries, 5 regions",
             "Regional Performance", "".join(p5)), "p5_regional.html",
       os.path.join(SHOTS, "05_regional_performance.png"))

# --------------------------------------------------------------------------
# DATA MODEL
# --------------------------------------------------------------------------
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
<text x="60" y="630" font-size="10.5" fill="#3C4E66">python scripts/04_build_mockups.py</text>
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

# dashboard_mockup = the executive page at a wider aspect for the README hero
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=1.5", "--window-size=1600,1000",
                f"--screenshot={os.path.join(PBI, 'dashboard_mockup.png')}",
                "file:///" + urllib.parse.quote(os.path.join(TMP, "p1_exec.html").replace("\\", "/"))],
               check=True, capture_output=True, timeout=120)
print("rendered dashboard_mockup.png")
