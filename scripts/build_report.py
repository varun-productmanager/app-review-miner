#!/usr/bin/env python3
"""Build the one-file HTML report: a tab per app, then a comparison and summary tab.

Usage
  python build_report.py --work work --data data --findings work/findings.json --out report.html

Reads
  work/stats.json, work/clean.csv     from stats.py / prepare.py (all numbers come from here)
  data/*.meta.json                    from fetch_reviews.py (logo, store rating, total ratings)
  findings.json                       the words, written after reading the reviews (schema below)

findings.json
{
  "your_app": "Your App",                         # label used in the CSV; gets the first tab
  "country": "India",
  "theme_names": {"support.unreachable": "Can't reach customer care"},   # optional plain names
  "apps": {
    "<label>": {
      "headline": "One plain sentence: the main thing this app's users say.",
      "problems": [                                # top 3, in order
        {"title": "...", "theme": "support.unreachable",   # theme (or area) to pull numbers from
         "what": "What happens, in plain words.",
         "quotes": [{"text": "English quote", "original": "original if not English, else empty"}],
         "fix": "What to change.", "measure": "How you will know it worked."}
      ],
      "love": ["..."], "asks": ["..."],
      "week_note": "One line on the weekly trend, or empty."
    }
  },
  "summary": {
    "headline": "...",
    "changes": [{"title": "...", "why": "...", "how": "..."}],          # 2 to 5, your app
    "opportunities": [{"title": "...", "detail": "..."}],              # where competitors are weak
    "watch": [{"title": "...", "detail": "..."}],                      # where you are behind or at risk
    "cant_tell": ["..."]
  }
}
Standard library only. Plain language, no decorative symbols.
"""
import argparse
import csv
import datetime as dt
import glob
import html
import json
import os

AREA_NAMES = {
    "support": "Customer support", "credit": "Loans", "hardware": "Soundbox and devices",
    "pricing": "Charges and fees", "payments": "Payments", "settlement": "Money reaching the bank",
    "app": "App not opening or slow", "trust": "Trust and blocked accounts", "login": "Login",
    "kyc": "KYC and documents", "ux": "Screens and missing details", "onboarding": "Getting started",
    "notifications": "Calls and messages", "account": "Closing the account", "feature": "Missing features",
    "rewards": "Cashback and rewards", "travel": "Travel bookings", "invest": "Investments and gold",
    "insurance": "Insurance", "bills": "Bills and recharge", "privacy": "Privacy and data",
}


def area_name(a):
    """Plain name for an area prefix; unknown prefixes get a capital first letter."""
    a = a or ""
    return AREA_NAMES.get(a, a.capitalize())


def e(s):
    return html.escape(str(s if s is not None else ""))


def pct(x, d=0):
    if x is None:
        return "-"
    return f"{x * 100:.{d}f}%"


def big(n):
    if n is None:
        return "-"
    n = float(n)
    if n >= 1e7:
        return f"{n / 1e7:.1f} crore"
    if n >= 1e5:
        return f"{n / 1e5:.1f} lakh"
    return f"{int(n):,}"


def nice_theme(slug, names):
    if slug in names:
        return names[slug]
    if "." not in slug:
        return AREA_NAMES.get(slug, slug.capitalize())
    s = slug.split(".", 1)[1].replace("-", " ")
    return s[:1].upper() + s[1:]


def short_date(iso):
    d = dt.date.fromisoformat(iso[:10])
    return d.strftime("%d %b").lstrip("0")


CSS = """
:root{--ink:#1d1f24;--muted:#646873;--line:#e5e3de;--bg:#f7f6f3;--card:#fff;--red:#c2410c;--red-bg:#fdf0e8;
--green:#157f3d;--green-bg:#eaf7ef;--amber:#9a6700;--amber-bg:#fdf6e3;--blue:#2f5bd3;--grey:#cfccc4}
*{box-sizing:border-box}
body{margin:0;font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
main{max-width:1100px;margin:0 auto;padding:28px 24px 60px}
.top h1{font-size:24px;margin:0}
.top p{color:var(--muted);margin:4px 0 18px}
.tabs{display:flex;gap:6px;border-bottom:2px solid var(--line);margin-bottom:24px;flex-wrap:wrap}
.tab{display:flex;align-items:center;gap:8px;padding:10px 14px;border:0;background:none;font:inherit;font-weight:600;
color:var(--muted);cursor:pointer;border-bottom:3px solid transparent;margin-bottom:-2px}
.logo{display:inline-block;background-size:cover;background-position:center;flex:none}
.tab .logo{width:22px;height:22px;border-radius:6px}
.tab.on{color:var(--ink);border-bottom-color:var(--blue)}
.tab .you{font-size:11px;font-weight:600;background:#e8eefc;color:var(--blue);border-radius:4px;padding:1px 6px}
.panel{display:none}.panel.on{display:block}
.head{display:flex;gap:18px;align-items:center;margin-bottom:8px}
.head .logo{width:64px;height:64px;border-radius:14px;border:1px solid var(--line)}
.head h2{margin:0;font-size:24px}
.head p{margin:2px 0 0;color:var(--muted)}
.headline{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:10px;
padding:14px 18px;font-size:17px;margin:16px 0 4px}
h3{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:34px 0 10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
.note{color:var(--muted);font-size:13px;margin:8px 0 0}
.funnel{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.step{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.step b{display:block;font-size:22px}
.step span{color:var(--muted);font-size:13px;line-height:1.35;display:block}
.step.hi{border-color:#b9c8f3;background:#f3f6fe}
.mix{display:flex;height:16px;margin:6px 0 4px;gap:1px}
.mix i{position:relative;cursor:default;outline:none}
.mix i:first-child{border-radius:8px 0 0 8px}.mix i:last-child{border-radius:0 8px 8px 0}.mix i:only-child{border-radius:8px}
.mix i:hover,.mix i:focus{filter:brightness(.9)}
.mix i:hover::after,.mix i:focus::after{content:attr(data-tip);position:absolute;bottom:24px;left:50%;transform:translateX(-50%);
background:#1d1f24;color:#fff;padding:5px 9px;border-radius:6px;font-size:12.5px;font-style:normal;white-space:nowrap;z-index:5;pointer-events:none}
.mix i:last-child:hover::after,.mix i:last-child:focus::after{left:auto;right:0;transform:none}
.mix i{display:block;height:100%}
.mixrow{display:grid;grid-template-columns:170px 1fr;gap:12px;align-items:center;font-size:13px}
.legend{display:flex;gap:14px;font-size:12px;color:var(--muted);flex-wrap:wrap;margin-top:6px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.bars .row{display:grid;grid-template-columns:220px 1fr 90px 130px;gap:14px;align-items:center;padding:8px 0;border-bottom:1px solid #f0eee9}
.bars .row:last-child{border-bottom:0}
.bars .hdr{font-size:12px;color:var(--muted);padding-top:0}
.bar{height:12px;background:#f0eee9;border-radius:6px;overflow:hidden}
.bar i{display:block;height:100%;background:var(--red);border-radius:6px}
.num{font-variant-numeric:tabular-nums}
.weeks svg{width:100%;height:auto;display:block}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;color:var(--muted);font-weight:600}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
tr.faded td{color:#a6a39b}
.bad{background:var(--red-bg)}.good{background:var(--green-bg)}
.up{color:var(--red);font-weight:600}.down{color:var(--green);font-weight:600}
.prob{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin-bottom:12px;
display:grid;grid-template-columns:34px 1fr;gap:4px 14px}
.prob .k{grid-row:1 / span 5;font-size:24px;font-weight:700;color:var(--red)}
.prob h4{margin:0;font-size:17px}
.prob .meta{font-size:13px;color:var(--muted)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:6px}
.quote{background:#f5f4f0;border-radius:8px;padding:10px 12px;font-size:14px}
.quote .orig{display:block;color:var(--muted);font-size:12.5px;margin-top:4px}
.fix{background:var(--green-bg);border-radius:8px;padding:10px 12px;font-size:14px}
.fix b{color:var(--green)}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:12px}
ul.plain{margin:0;padding-left:18px}ul.plain li{margin:4px 0}
.changes{counter-reset:c}
.change{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px 14px 56px;margin-bottom:10px;position:relative}
.change:before{counter-increment:c;content:counter(c);position:absolute;left:18px;top:12px;font-size:22px;font-weight:700;color:var(--blue)}
.change h4{margin:0 0 4px;font-size:16px}
.change p{margin:2px 0;font-size:14px}
.score .logo{width:20px;height:20px;border-radius:5px;vertical-align:-5px;margin-right:6px}
.tag{display:inline-block;font-size:11.5px;border-radius:4px;padding:1px 6px;background:#eeece7;color:var(--muted);margin-left:6px;font-weight:500}
footer{margin-top:40px;color:var(--muted);font-size:12.5px;border-top:1px solid var(--line);padding-top:14px}
@media (max-width:640px){.bars .row{grid-template-columns:150px 1fr 70px}
.bars .row .extra{display:none}}
@media (max-width:860px){.two,.cols{grid-template-columns:1fr}}
"""

JS = """
document.querySelectorAll('.tab').forEach(function(t){t.addEventListener('click',function(){
document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('on')});
document.querySelectorAll('.panel').forEach(function(x){x.classList.remove('on')});
t.classList.add('on');document.getElementById(t.dataset.p).classList.add('on');window.scrollTo(0,0);});});
"""

STAR_COLORS = {5: "#2e8b57", 4: "#8cc49f", 3: "#e3c66b", 2: "#ee9a6b", 1: "#c2410c"}


def mix_bar(counts, noun="ratings"):
    """Stacked star bar. Hovering a segment shows its count and share."""
    tot = sum(counts.get(k, 0) for k in range(1, 6)) or 1
    segs = []
    for k in range(5, 0, -1):
        c = counts.get(k, 0)
        if not c:
            continue
        cnt = big(c) if c >= 100000 else f"{c:,}"
        tip = f"{k} star: {cnt} {noun} ({c / tot:.1%})"
        segs.append(f'<i style="flex:{c / tot:.5f} 0 6px;background:{STAR_COLORS[k]}" data-tip="{e(tip)}" tabindex="0" aria-label="{e(tip)}"></i>')
    return '<div class="mix">' + "".join(segs) + "</div>"


def week_chart(weekly, min_reviews):
    if not weekly:
        return ""
    W, H, pad_l, pad_b, pad_t = 760, 200, 40, 34, 16
    n = len(weekly)
    slot = (W - pad_l - 40) / n
    maxv = max(w["reviews"] for w in weekly) or 1
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Weekly reviews and share of 1 and 2 star reviews">']
    for frac in (0, .25, .5):
        y = pad_t + (H - pad_t - pad_b) * (1 - frac / .5)
        out.append(f'<line x1="{pad_l}" x2="{W - 40}" y1="{y:.1f}" y2="{y:.1f}" stroke="#eeece7"/>')
        out.append(f'<text x="{W - 34}" y="{y + 4:.1f}" font-size="11" fill="#c2410c">{int(frac * 100)}%</text>')
    pts = []
    for i, w in enumerate(weekly):
        x = pad_l + i * slot
        h = (H - pad_t - pad_b) * w["reviews"] / maxv
        faded = w["reviews"] < min_reviews
        out.append(f'<rect x="{x + slot * .18:.1f}" y="{H - pad_b - h:.1f}" width="{slot * .64:.1f}" height="{h:.1f}" rx="3" '
                   f'fill="{"#e4e2dc" if faded else "#c9d4f2"}"/>')
        out.append(f'<text x="{x + slot / 2:.1f}" y="{H - pad_b - h - 4:.1f}" font-size="11" text-anchor="middle" fill="#646873">{w["reviews"]}</text>')
        out.append(f'<text x="{x + slot / 2:.1f}" y="{H - 14}" font-size="11" text-anchor="middle" fill="#646873">{short_date(w["week"])}</text>')
        if w["low_share"] is not None and not faded:
            y = pad_t + (H - pad_t - pad_b) * (1 - min(w["low_share"], .5) / .5)
            pts.append((x + slot / 2, y, w["low_share"]))
    if len(pts) > 1:
        out.append('<polyline fill="none" stroke="#c2410c" stroke-width="2.5" points="' +
                   " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts) + '"/>')
    for x, y, v in pts:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#c2410c"/>')
        out.append(f'<text x="{x:.1f}" y="{y - 9:.1f}" font-size="11" text-anchor="middle" fill="#c2410c" font-weight="600" '
                   f'paint-order="stroke" stroke="#fff" stroke-width="3">{v:.0%}</text>')
    out.append("</svg>")
    return "".join(out)


def app_panel(label, d, meta, f, names, min_reviews, pid, is_you, quotes_lookup):
    fu = d["funnel"]
    play = meta.get("play") or {}
    ios = meta.get("appstore") or {}
    store_ratings = (play.get("ratings") or 0) + (ios.get("ratings") or 0)
    written = play.get("reviews")
    icon = meta.get("logo_class")
    store_score = play.get("score") or ios.get("score")
    p = [f'<section class="panel{" on" if is_you else ""}" id="{pid}">']
    p.append('<div class="head">' + (f'<span class="{icon}"></span>' if icon else "") +
             f'<div><h2>{e(label)}</h2><p>Store rating {store_score:.1f} out of 5 from {big(store_ratings)} ratings'
             + (f', {e(play.get("installs"))} installs on Google Play' if play.get("installs") else "") + '</p></div></div>'
             if store_score else f'<div class="head"><div><h2>{e(label)}</h2></div></div>')
    if f.get("headline"):
        p.append(f'<div class="headline">{e(f["headline"])}</div>')

    # volume funnel
    p.append('<h3>How many reviews this is based on</h3><div class="funnel">')
    p.append(f'<div class="step"><b>{big(store_ratings)}</b><span>star ratings in the stores, all time</span></div>')
    p.append(f'<div class="step"><b>{big(written) if written else "-"}</b><span>of them came with a written review (Google Play)</span></div>')
    p.append(f'<div class="step"><b>{fu["reviews"]:,}</b><span>latest written reviews read here, {short_date(fu["date_from"])} {fu["date_from"][:4]} to {short_date(fu["date_to"])} {fu["date_to"][:4]}</span></div>')
    p.append(f'<div class="step hi"><b>{fu["meaningful"]:,}</b><span>said something specific ({fu["meaningful"] / fu["reviews"]:.0%}). The rest were only "good", "nice" or emojis</span></div>')
    p.append(f'<div class="step"><b>{fu["tagged"]:,}</b><span>read one by one and sorted into problems</span></div>')
    p.append('</div>')
    hist = play.get("histogram")
    rec = {k: 0 for k in range(1, 6)}
    for k, v in (d.get("rating_mix") or {}).items():
        rec[int(k)] = int(v)
    p.append('<div class="card" style="margin-top:12px">')
    if hist:
        p.append(f'<div class="mixrow"><div>All Google Play ratings</div>{mix_bar({i + 1: v for i, v in enumerate(hist)}, "ratings")}</div>')
    p.append(f'<div class="mixrow"><div>Latest {fu["reviews"]:,} written reviews</div>{mix_bar(rec, "reviews")}</div>')
    p.append('<div class="legend">' + "".join(f'<span><i style="background:{STAR_COLORS[k]}"></i>{k} star</span>' for k in range(5, 0, -1)) + '<span>Hover over a bar to see the count</span></div>')
    low_all = (hist[0] + hist[1]) / sum(hist) if hist else None
    p.append(f'<p class="note">{fu["low_star"] / fu["reviews"]:.0%} of the latest written reviews are 1 or 2 stars'
             + (f', against {low_all:.0%} of all ratings. People who write are more often unhappy.' if low_all is not None else ".") + '</p></div>')

    # what pulls the stars down
    areas = [a for a in d["areas"] if a["rating_drag"] > 0][:8]
    if areas:
        mx = max(a["rating_drag"] for a in areas)
        p.append('<h3>What is pulling the rating down</h3><div class="card bars">')
        p.append('<div class="row hdr"><div>Problem area</div><div></div><div style="text-align:right">Stars lost</div><div class="extra">Share of reviews, their average stars</div></div>')
        for a in areas:
            p.append(f'<div class="row"><div>{e(area_name(a["area"]))}</div>'
                     f'<div class="bar"><i style="width:{a["rating_drag"] / mx * 100:.0f}%"></i></div>'
                     f'<div class="num" style="text-align:right">{a["rating_drag"]:.2f}</div>'
                     f'<div class="extra num">{pct(a["share"], 1)} of reviews, {a["avg_rating"]:.1f} stars</div></div>')
        p.append('</div><p class="note">Stars lost: how much higher the average rating of these reviews would be if the people '
                 'with this problem had rated like everyone else. It shows which problem hurts the rating most, not only which is mentioned most.</p>')

    # weekly trend
    weekly = d.get("weekly") or []
    if weekly:
        last = dt.date.fromisoformat(fu["date_to"])
        p.append('<h3>Week by week</h3><div class="card weeks">')
        p.append(week_chart(weekly, min_reviews))
        p.append('<div class="legend"><span><i style="background:#c9d4f2"></i>Reviews that week</span>'
                 '<span><i style="background:#c2410c"></i>Share that were 1 or 2 stars</span>'
                 f'<span><i style="background:#e4e2dc"></i>Fewer than {min_reviews} reviews, not enough to read a trend</span></div>')
        lw = dt.date.fromisoformat(weekly[-1]["week"])
        if (last - lw).days < 6:
            p.append(f'<p class="note">The last week is partial, up to {short_date(fu["date_to"])}.</p>')
        moves = [m for m in d.get("moves") or []
                 if abs(m["change_pts"]) >= 2 and m["tagged_before"] + m["tagged_after"] >= 10]
        if moves:
            p.append('<table style="margin-top:10px"><tr><th>Problem area</th><th class="n">Earlier weeks</th><th class="n">Later weeks</th><th>Change</th></tr>')
            for m in moves[:5]:
                cls = "up" if m["change_pts"] > 0 else "down"
                word = "up" if m["change_pts"] > 0 else "down"
                p.append(f'<tr><td>{e(area_name(m["area"]))}</td><td class="n">{pct(m["before"], 1)}</td>'
                         f'<td class="n">{pct(m["after"], 1)}</td><td class="{cls}">{word} {abs(m["change_pts"]):.1f} points</td></tr>')
            p.append('</table>')
            mv = moves[0]
            p.append(f'<p class="note">Earlier weeks: {", ".join(short_date(w) for w in mv["weeks_before"])}. Later weeks: '
                     f'{", ".join(short_date(w) for w in mv["weeks_after"])}. Shares are of reviews in those weeks. Small changes on few reviews can be noise.</p>')
        if f.get("week_note"):
            p.append(f'<p class="note" style="color:var(--ink)">{e(f["week_note"])}</p>')
        p.append('</div>')

    # problems in users' words
    probs = f.get("problems") or []
    if probs:
        p.append("<h3>The top problems, in users' own words</h3>")
        themes = {t["theme"]: t for t in d["themes"]}
        areas_by = {a["area"]: a for a in d["areas"]}
        for i, pr in enumerate(probs, 1):
            t = themes.get(pr.get("theme")) or areas_by.get(pr.get("theme"))
            meta_line = ""
            if t:
                n = t["tagged"]
                conf = "enough reviews to trust" if n >= 20 else "a clear pattern" if n >= 8 else "an early signal"
                meta_line = (f'{pct(t["share"], 1)} of reviews, average {t["avg_rating"]:.1f} stars, {t["rating_drag"]:.2f} stars lost. '
                             f'Based on {n} reviews read, {conf}.')
            q = pr.get("quotes") or []
            qhtml = "".join(f'<div class="quote">"{e(x["text"])}"' + (f'<span class="orig">{e(x["original"])}</span>' if x.get("original") else "") + '</div>' for x in q[:2])
            fix = ""
            if pr.get("fix"):
                fix = (f'<div class="fix"><b>What to change:</b> {e(pr["fix"])}'
                       + (f'<br><b>How to know it worked:</b> {e(pr["measure"])}' if pr.get("measure") else "") + '</div>')
            body = (f'<div class="two"><div style="display:grid;gap:8px">{qhtml}</div>{fix}</div>' if fix
                    else f'<div class="two">{qhtml}</div>')
            p.append(f'<div class="prob"><div class="k">{i}</div><h4>{e(pr["title"])}</h4><div class="meta">{e(meta_line)}</div>'
                     f'<div>{e(pr.get("what", ""))}</div>{body}</div>')

    if f.get("love") or f.get("asks"):
        p.append('<div class="cols" style="margin-top:24px">')
        if f.get("love"):
            p.append('<div class="card" style="background:var(--green-bg);border-color:#c4e6cf"><h3 style="margin-top:0">What users like</h3><ul class="plain">'
                     + "".join(f"<li>{e(x)}</li>" for x in f["love"]) + "</ul></div>")
        if f.get("asks"):
            p.append('<div class="card"><h3 style="margin-top:0">What users ask for</h3><ul class="plain">'
                     + "".join(f"<li>{e(x)}</li>" for x in f["asks"]) + "</ul></div>")
        p.append("</div>")
    p.append("</section>")
    return "".join(p)


def summary_panel(order, stats, metas, fs, you, names):
    s = fs.get("summary") or {}
    p = ['<section class="panel" id="p-summary">']
    if s.get("headline"):
        p.append(f'<div class="headline" style="margin-top:0">{e(s["headline"])}</div>')
    p.append('<h3>Scoreboard</h3><div class="card score"><table><tr><th>App</th><th class="n">Store rating</th>'
             '<th class="n">Latest written reviews, average</th><th class="n">1 or 2 stars</th><th>Biggest problem by stars lost</th></tr>')
    for app in order:
        d, m = stats[app], metas.get(app, {})
        play = m.get("play") or {}
        icon = m.get("logo_class")
        top = (d["areas"] or [{}])[0]
        lowshare = d["funnel"]["low_star"] / d["funnel"]["reviews"]
        p.append(f'<tr><td>' + (f'<span class="{icon}"></span>' if icon else "") + f'{e(app)}' + ('<span class="tag">your app</span>' if app == you else "") +
                 f'</td><td class="n">{(play.get("score") or 0):.1f}</td><td class="n">{d["avg_rating"]:.2f}</td>'
                 f'<td class="n">{lowshare:.0%}</td><td>{e(area_name(top.get("area")))}</td></tr>')
    p.append('</table></div>')

    # area comparison
    all_areas = []
    for app in order:
        for a in stats[app]["areas"]:
            if a["area"] not in all_areas and a["rating_drag"] > 0:
                all_areas.append(a["area"])
    rank = {ar: max(next((a["rating_drag"] for a in stats[app]["areas"] if a["area"] == ar), 0) for app in order) for ar in all_areas}
    all_areas = sorted(all_areas, key=lambda ar: -rank[ar])[:10]
    p.append('<h3>Problem areas side by side</h3><div class="card"><table><tr><th>Problem area</th>' +
             "".join(f'<th class="n">{e(app)}</th>' for app in order) + '</tr>')
    for ar in all_areas:
        vals = {}
        for app in order:
            a = next((x for x in stats[app]["areas"] if x["area"] == ar), None)
            vals[app] = a["share"] if a else 0.0
        hi, lo = max(vals.values()), min(vals.values())
        row = f'<tr><td>{e(area_name(ar))}</td>'
        for app in order:
            v = vals[app]
            cls = ""
            if hi - lo >= 0.01 and len(order) > 1:
                cls = "bad" if v == hi else "good" if v == lo else ""
            row += f'<td class="n {cls}">{pct(v, 1)}</td>'
        p.append(row + "</tr>")
    p.append('</table><p class="note">Share of each app\'s reviews that mention the problem. Red marks the app where it is most common, '
             'green where it is least common.</p></div>')

    if s.get("changes"):
        p.append(f'<h3>Top {len(s["changes"])} things to change in {e(you)}</h3><div class="changes">')
        for c in s["changes"]:
            p.append(f'<div class="change"><h4>{e(c["title"])}</h4><p>{e(c.get("why", ""))}</p>'
                     + (f'<p><b>How:</b> {e(c["how"])}</p>' if c.get("how") else "") + '</div>')
        p.append('</div>')
    if s.get("opportunities") or s.get("watch"):
        p.append('<div class="cols" style="margin-top:12px">')
        if s.get("opportunities"):
            p.append('<div class="card" style="background:var(--green-bg);border-color:#c4e6cf"><h3 style="margin-top:0">Where competitors are weak</h3><ul class="plain">'
                     + "".join(f'<li><b>{e(o["title"])}.</b> {e(o.get("detail", ""))}</li>' for o in s["opportunities"]) + '</ul></div>')
        if s.get("watch"):
            p.append('<div class="card" style="background:var(--amber-bg);border-color:#efdca6"><h3 style="margin-top:0">Where to be careful</h3><ul class="plain">'
                     + "".join(f'<li><b>{e(o["title"])}.</b> {e(o.get("detail", ""))}</li>' for o in s["watch"]) + '</ul></div>')
        p.append('</div>')
    if s.get("cant_tell"):
        p.append('<h3>What reviews cannot tell you</h3><div class="card"><ul class="plain">' +
                 "".join(f"<li>{e(x)}</li>" for x in s["cant_tell"]) + '</ul></div>')
    p.append('</section>')
    return "".join(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--findings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-week-reviews", type=int, default=30)
    a = ap.parse_args()

    stats = json.load(open(os.path.join(a.work, "stats.json"), encoding="utf-8"))
    fs = json.load(open(a.findings, encoding="utf-8"))
    metas = {}
    for fp in glob.glob(os.path.join(a.data, "*.meta.json")):
        m = json.load(open(fp, encoding="utf-8"))
        metas[m.get("label")] = m
    with open(os.path.join(a.work, "clean.csv"), encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for app in stats:
        mix = {}
        for r in rows:
            if r["app"] == app:
                mix[r["rating"]] = mix.get(r["rating"], 0) + 1
        stats[app]["rating_mix"] = mix

    you = fs.get("your_app") or next(iter(stats))
    order = [you] + [x for x in stats if x != you]
    logo_css = ""
    for i, app in enumerate(order):
        m = metas.get(app, {})
        src = m.get("icon_data") or (m.get("play") or {}).get("icon") or (m.get("appstore") or {}).get("icon")
        if src:
            logo_css += f'.logo-{i}{{background-image:url("{src}")}}'
            m["logo_class"] = f"logo logo-{i}"
    names = fs.get("theme_names") or {}
    dates = [stats[x]["funnel"]["date_to"] for x in order]
    out = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
           f'<title>App reviews: {e(you)}</title><style>{CSS}{logo_css}</style></head><body><main>',
           f'<div class="top"><h1>What users say in app store reviews</h1><p>{e(you)} compared with '
           f'{e(", ".join(order[1:]) or "no competitors")}. {e(fs.get("country", ""))}, reviews up to {short_date(max(dates))} {max(dates)[:4]}.</p></div>',
           '<nav class="tabs">']
    for i, app in enumerate(order):
        m = metas.get(app, {})
        icon = m.get("logo_class")
        out.append(f'<button class="tab{" on" if i == 0 else ""}" data-p="p-{i}">' + (f'<span class="{icon}"></span>' if icon else "")
                   + f'{e(app)}' + ('<span class="you">your app</span>' if app == you else "") + '</button>')
    out.append('<button class="tab" data-p="p-summary">Comparison and summary</button></nav>')
    for i, app in enumerate(order):
        out.append(app_panel(app, stats[app], metas.get(app, {}), (fs.get("apps") or {}).get(app, {}), names,
                             a.min_week_reviews, f"p-{i}", i == 0, None))
    out.append(summary_panel(order, stats, metas, fs, you, names))
    out.append('<footer>How this was made: the latest public reviews were downloaded from Google Play and the App Store. '
               'Reviews with no real content were counted but not read in detail. A sample of the rest was read one by one, with extra '
               '1 and 2 star reviews, then weighted back to the real star mix. Percentages are shares of reviews, not of all users.</footer>')
    out.append(f'</main><script>{JS}</script></body></html>')
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write("".join(out))
    print(f"Wrote {a.out}")


if __name__ == "__main__":
    main()
