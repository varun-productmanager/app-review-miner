#!/usr/bin/env python3
"""Join Claude's tags with the cleaned reviews and compute the numbers the report needs.

Usage
  python stats.py --work work [--recent-months 2]

Reads
  work/clean.csv          from prepare.py
  work/tags/*.jsonl       one JSON object per tagged review:
      {"id": "r00012", "themes": ["payments.debited-not-credited"], "sentiment": "neg",
       "severity": 3, "competitors": ["PhonePe"], "switch": "to", "request": null}

Writes
  work/stats.json   per app: overview, themes (share, avg rating, rating drag, trend, versions),
                    competitor and switching counts, feature requests
  work/stats.md     the same as readable tables

How the estimates work
  The sample over-reads low ratings on purpose, so every tagged review carries a weight
  (non-trivial reviews with that star rating ÷ tagged reviews with that star rating).
  Trivial reviews ("good app") are added back with weight 1 and no themes.
  Rating drag = share × (avg rating without the theme − avg rating with it):
  roughly how many stars the app's average would rise if the theme's reviewers rated
  like everyone else. It ranks problems by cost, not by volume.
Standard library only.
"""
import argparse
import csv
import glob
import json
import math
import os
from collections import Counter, defaultdict


def load_tags(work):
    tags = {}
    for fp in sorted(glob.glob(os.path.join(work, "tags", "*.jsonl"))):
        with open(fp, encoding="utf-8") as fh:
            for ln, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    t = json.loads(line)
                except json.JSONDecodeError as e:
                    print(f"skip {os.path.basename(fp)}:{ln}: {e}")
                    continue
                t["themes"] = [s.strip().lower() for s in (t.get("themes") or []) if s and s.strip()]
                tags[t["id"]] = t
    return tags


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - m) / d), min(1.0, (c + m) / d))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--recent-months", type=int, default=2, help="months counted as 'recent' for trends")
    ap.add_argument("--weeks", type=int, default=8, help="weeks shown in the weekly trend")
    ap.add_argument("--min-week-reviews", type=int, default=30,
                    help="weeks with fewer reviews are shown faded and left out of 'sharp moves'")
    a = ap.parse_args()

    with open(os.path.join(a.work, "clean.csv"), encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["rating"] = int(r["rating"])
        r["trivial"] = int(r["trivial"])
        # Play and App Store number their builds differently, so keep versions per store
        r["version"] = f'{r["store"]}:{r["version"]}' if r.get("version") else ""
    tags = load_tags(a.work)
    if not tags:
        raise SystemExit("No tags found in work/tags/*.jsonl")
    unknown = [i for i in tags if i not in {r["id"] for r in rows}]
    if unknown:
        print(f"warning: {len(unknown)} tag ids not in clean.csv (e.g. {unknown[:3]})")

    out, md = {}, []
    by_app = defaultdict(list)
    for r in rows:
        by_app[r["app"]].append(r)

    for app, rs in by_app.items():
        pool = Counter(r["rating"] for r in rs if not r["trivial"])
        tagged = [r for r in rs if r["id"] in tags]
        if not tagged:
            continue
        tcount = Counter(r["rating"] for r in tagged)
        w = {k: pool[k] / tcount[k] for k in tcount}
        units = []  # (weight, rating, themes, row, tag)
        for r in tagged:
            units.append((w[r["rating"]], r["rating"], set(tags[r["id"]]["themes"]), r, tags[r["id"]]))
        for r in rs:
            if r["trivial"]:
                units.append((1.0, r["rating"], set(), r, None))
        W = sum(u[0] for u in units)
        avg_all = sum(u[0] * u[1] for u in units) / W

        months = sorted({r["month"] for r in rs if r["month"]})
        recent = set(months[-a.recent_months:]) if len(months) > a.recent_months else set()
        Wrecent = sum(u[0] for u in units if u[3]["month"] in recent)
        Wearlier = W - Wrecent

        themes = Counter(t for u in units for t in u[2])
        theme_rows = []
        for th, n_tagged in themes.items():
            with_ = [u for u in units if th in u[2]]
            without = [u for u in units if th not in u[2]]
            ww = sum(u[0] for u in with_)
            wo = sum(u[0] for u in without)
            avg_w = sum(u[0] * u[1] for u in with_) / ww
            avg_wo = sum(u[0] * u[1] for u in without) / wo if wo else avg_all
            share = ww / W
            lo, hi = wilson(n_tagged, len(tagged))
            rec = sum(u[0] for u in with_ if u[3]["month"] in recent)
            share_recent = rec / Wrecent if Wrecent else None
            share_earlier = (ww - rec) / Wearlier if Wearlier else None
            vers = Counter(u[3]["version"] for u in with_ if u[3]["version"])
            sev = [u[4].get("severity") for u in with_ if u[4] and isinstance(u[4].get("severity"), (int, float))]
            theme_rows.append({
                "theme": th,
                "tagged": n_tagged,
                "share": round(share, 4),
                "share_ci_unweighted": [round(lo, 3), round(hi, 3)],
                "avg_rating": round(avg_w, 2),
                "rating_drag": round(share * (avg_wo - avg_w), 4),
                "share_recent": round(share_recent, 4) if share_recent is not None else None,
                "share_earlier": round(share_earlier, 4) if share_earlier is not None else None,
                "top_versions": dict(vers.most_common(4)),
                "avg_severity": round(sum(sev) / len(sev), 2) if sev else None,
                "example_ids": [u[3]["id"] for u in sorted(with_, key=lambda u: (u[1], -len(u[3]["text"])))[:6]],
            })
        theme_rows.sort(key=lambda t: -t["rating_drag"])

        # version view: share of low ratings and top theme per version (versions with ≥15 reviews)
        vstats = []
        vc = Counter(r["version"] for r in rs if r["version"])
        for v, n in vc.items():
            if n < 15:
                continue
            vr = [r for r in rs if r["version"] == v]
            vu = [u for u in units if u[3]["version"] == v]
            vw = sum(u[0] for u in vu)
            top = Counter()
            for u in vu:
                for t in u[2]:
                    top[t] += u[0]
            vstats.append({
                "version": v, "reviews": n,
                "avg_rating": round(sum(r["rating"] for r in vr) / n, 2),
                "low_share": round(sum(1 for r in vr if r["rating"] <= 2) / n, 3),
                "first_seen": min(r["date"] for r in vr if r["date"]),
                "top_themes": {t: round(x / vw, 3) for t, x in top.most_common(3)} if vw else {},
            })
        vstats.sort(key=lambda x: x["first_seen"])

        # problem areas: themes grouped by their prefix (support, credit, hardware ...)
        def area_of(t):
            return t.split(".", 1)[0]
        areas = []
        for ar in sorted({area_of(t) for t in themes if area_of(t) not in ("praise", "other")}):
            with_ = [u for u in units if any(area_of(t) == ar for t in u[2])]
            without = [u for u in units if not any(area_of(t) == ar for t in u[2])]
            ww = sum(u[0] for u in with_)
            wo = sum(u[0] for u in without)
            avg_w = sum(u[0] * u[1] for u in with_) / ww
            avg_wo = sum(u[0] * u[1] for u in without) / wo if wo else avg_all
            areas.append({"area": ar, "tagged": len(with_), "share": round(ww / W, 4),
                          "avg_rating": round(avg_w, 2), "rating_drag": round(ww / W * (avg_wo - avg_w), 4),
                          "themes": sorted({t for u in with_ for t in u[2] if area_of(t) == ar})})
        areas.sort(key=lambda x: -x["rating_drag"])

        # weekly trend (ISO weeks, Monday start). Volume and stars use every review;
        # area shares use the weighted tagged sample, so treat small weeks with care.
        import datetime as _dt
        def week_of(d):
            try:
                dt = _dt.date.fromisoformat(d[:10])
            except ValueError:
                return None
            return (dt - _dt.timedelta(days=dt.weekday())).isoformat()
        for u in units:
            u[3]["week"] = week_of(u[3]["date"] or "")
        for r in rs:
            r["week"] = week_of(r["date"] or "")
        all_weeks = sorted({r["week"] for r in rs if r["week"]})
        last = _dt.date.fromisoformat(all_weeks[-1]) if all_weeks else None
        weeks = [(last - _dt.timedelta(weeks=i)).isoformat() for i in range(a.weeks - 1, -1, -1)] if last else []
        weekly = []
        top_areas = [x["area"] for x in areas[:6]]
        for wk in weeks:
            wr = [r for r in rs if r["week"] == wk]
            wu = [u for u in units if u[3]["week"] == wk]
            wW = sum(u[0] for u in wu)
            weekly.append({
                "week": wk, "reviews": len(wr),
                "avg_rating": round(sum(r["rating"] for r in wr) / len(wr), 2) if wr else None,
                "low_share": round(sum(1 for r in wr if r["rating"] <= 2) / len(wr), 3) if wr else None,
                "tagged": sum(1 for u in wu if u[4]),
                "areas": {ar: round(sum(u[0] for u in wu if any(area_of(t) == ar for t in u[2])) / wW, 4) if wW else None
                          for ar in top_areas},
            })
        # sharp moves: among weeks with enough reviews, the later half vs the earlier half
        full_weeks = [w["week"] for w in weekly if w["reviews"] >= a.min_week_reviews]
        half = len(full_weeks) // 2
        early_w, late_w = set(full_weeks[:half]), set(full_weeks[half:])
        moves = []
        for ar in [x["area"] for x in areas]:
            def share_in(ws):
                uu = [u for u in units if u[3]["week"] in ws]
                tot = sum(u[0] for u in uu)
                hit = [u for u in uu if any(area_of(t) == ar for t in u[2])]
                return (sum(u[0] for u in hit) / tot if tot else None, sum(1 for u in hit if u[4]))
            (s1, n1), (s2, n2) = share_in(early_w), share_in(late_w)
            if s1 is None or s2 is None:
                continue
            if n1 + n2 < 6:
                continue
            moves.append({"area": ar, "weeks_before": sorted(early_w), "weeks_after": sorted(late_w), "before": round(s1, 4), "after": round(s2, 4), "tagged_before": n1,
                          "tagged_after": n2, "change_pts": round((s2 - s1) * 100, 1)})
        moves.sort(key=lambda m: -abs(m["change_pts"]))

        texts = [r for r in rs if (r.get("text") or "").strip()]
        funnel = {"reviews": len(rs), "with_text": len(texts),
                  "meaningful": sum(1 for r in texts if not r["trivial"]),
                  "content_free": sum(1 for r in texts if r["trivial"]),
                  "tagged": len(tagged),
                  "low_star": sum(1 for r in rs if r["rating"] <= 2),
                  "date_from": min(r["date"] for r in rs if r["date"]), "date_to": max(r["date"] for r in rs if r["date"]),
                  "stores": dict(Counter(r["store"] for r in rs))}

        comp = Counter()
        switch = Counter()
        for u in units:
            if not u[4]:
                continue
            for c in u[4].get("competitors") or []:
                comp[c.strip()] += 1
                if u[4].get("switch") in ("to", "from"):
                    switch[(c.strip(), u[4]["switch"])] += 1
        reqs = [{"id": u[3]["id"], "rating": u[1], "request": u[4]["request"]}
                for u in units if u[4] and u[4].get("request")]
        sent = Counter(u[4].get("sentiment") for u in units if u[4])

        out[app] = {
            "reviews": len(rs), "tagged": len(tagged), "avg_rating": round(avg_all, 2),
            "months": months, "recent_months": sorted(recent),
            "sentiment_tagged": dict(sent),
            "funnel": funnel, "areas": areas, "weekly": weekly, "moves": moves,
            "themes": theme_rows, "versions": vstats,
            "competitors": dict(comp.most_common()),
            "switching": {f"{c} ({d})": n for (c, d), n in switch.most_common()},
            "requests": reqs,
        }

        md.append(f"## {app}\n")
        md.append(f"{len(rs)} reviews, {len(tagged)} tagged, average ★{avg_all:.2f}. "
                  f"Recent = {', '.join(sorted(recent)) or 'n/a'}.\n")
        md.append("| Theme | Share | Avg ★ | Rating drag | Recent vs earlier | Tagged |")
        md.append("|---|---|---|---|---|---|")
        for t in theme_rows[:25]:
            trend = (f"{t['share_recent']:.1%} vs {t['share_earlier']:.1%}"
                     if t["share_recent"] is not None and t["share_earlier"] is not None else "–")
            md.append(f"| {t['theme']} | {t['share']:.1%} | {t['avg_rating']:.2f} | {t['rating_drag']:.3f} | {trend} | {t['tagged']} |")
        if vstats:
            md.append("\n| Version | First seen | Reviews | Avg ★ | 1–2★ share | Top themes |")
            md.append("|---|---|---|---|---|---|")
            for v in vstats:
                md.append(f"| {v['version']} | {v['first_seen']} | {v['reviews']} | {v['avg_rating']} | "
                          f"{v['low_share']:.0%} | {', '.join(f'{k} {x:.0%}' for k, x in v['top_themes'].items())} |")
        if comp:
            md.append(f"\nCompetitors mentioned (tagged reviews): {dict(comp.most_common())}")
            md.append(f"Switching: {out[app]['switching']}")
        md.append("")

    with open(os.path.join(a.work, "stats.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(a.work, "stats.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
