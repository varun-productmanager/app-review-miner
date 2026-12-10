#!/usr/bin/env python3
"""Fetch public app reviews from Google Play and/or the Apple App Store into a CSV.

Reviewer names and avatars are never stored: only the review text and metadata.

Usage
  # Find app ids first
  python fetch_reviews.py search "Your App" --country in

  # Fetch
  python fetch_reviews.py fetch --label "Your App" --play com.example.app --appstore 123456789 \
      --country in --langs en,hi --count 2000 --out data/your-app.csv

Google Play has no official API for other apps' reviews; this uses the open-source
`google-play-scraper` package (pip install google-play-scraper). Scraping may conflict with
Google Play's terms of service; you choose whether to use it. The App Store path uses Apple's
public customer-reviews RSS feed (about the 500 most recent reviews per country) and needs
no extra packages.
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.request

FIELDS = ["review_id", "store", "app", "date", "rating", "version", "title", "text",
          "thumbs_up", "has_reply", "lang_param"]


def _get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def search(term, country):
    print(f"Google Play (country={country}):")
    try:
        from google_play_scraper import search as gsearch
        for a in gsearch(term, lang="en", country=country, n_hits=6):
            print(f"  {a.get('appId'):45s} {a.get('title')}  ★{(a.get('score') or 0):.2f}  {a.get('installs')}")
    except ImportError:
        print("  (install google-play-scraper to search Google Play)")
    except Exception as e:  # network or parsing problems
        print(f"  error: {e}")
    print(f"App Store (country={country}):")
    try:
        q = urllib.parse.quote(term)
        data = _get_json(f"https://itunes.apple.com/search?term={q}&country={country}&entity=software&limit=6")
        for a in data.get("results", []):
            print(f"  {a['trackId']:<12} {a['trackName']}  ★{a.get('averageUserRating', 0):.2f}  ({a.get('userRatingCount', 0)} ratings)")
    except Exception as e:
        print(f"  error: {e}")


def fetch_play(app_id, label, country, langs, count):
    try:
        from google_play_scraper import reviews, Sort
    except ImportError:
        sys.exit("google-play-scraper is not installed: pip install google-play-scraper")
    rows = []
    per_lang = max(1, count // len(langs))
    for lang in langs:
        token, got = None, 0
        while got < per_lang:
            batch, token = reviews(app_id, lang=lang, country=country, sort=Sort.NEWEST,
                                   count=min(200, per_lang - got), continuation_token=token)
            if not batch:
                break
            for r in batch:
                at = r.get("at")
                rows.append({
                    "review_id": r.get("reviewId"),
                    "store": "play",
                    "app": label,
                    "date": at.strftime("%Y-%m-%d") if at else "",
                    "rating": r.get("score"),
                    "version": r.get("reviewCreatedVersion") or r.get("appVersion") or "",
                    "title": "",
                    "text": (r.get("content") or "").replace("\r", " ").strip(),
                    "thumbs_up": r.get("thumbsUpCount") or 0,
                    "has_reply": 1 if r.get("replyContent") else 0,
                    "lang_param": lang,
                })
            got += len(batch)
            if token is None or getattr(token, "token", None) is None:
                break
            time.sleep(0.5)  # be gentle
        print(f"  play {app_id} lang={lang}: {got} reviews", file=sys.stderr)
    return rows


def fetch_appstore(app_id, label, country):
    rows = []
    for page in range(1, 11):
        url = f"https://itunes.apple.com/{country}/rss/customerreviews/page={page}/id={app_id}/sortby=mostrecent/json"
        try:
            feed = _get_json(url).get("feed", {})
        except Exception as e:
            print(f"  appstore page {page}: {e}", file=sys.stderr)
            break
        entries = feed.get("entry", [])
        if isinstance(entries, dict):
            entries = [entries]
        entries = [e for e in entries if "im:rating" in e]
        if not entries:
            break
        for e in entries:
            rows.append({
                "review_id": e.get("id", {}).get("label", ""),
                "store": "appstore",
                "app": label,
                "date": (e.get("updated", {}).get("label", "") or "")[:10],
                "rating": int(e["im:rating"]["label"]),
                "version": e.get("im:version", {}).get("label", ""),
                "title": e.get("title", {}).get("label", "").strip(),
                "text": e.get("content", {}).get("label", "").replace("\r", " ").strip(),
                "thumbs_up": int(e.get("im:voteSum", {}).get("label", 0) or 0),
                "has_reply": 0,
                "lang_param": "",
            })
        time.sleep(0.5)
    print(f"  appstore {app_id}: {len(rows)} reviews", file=sys.stderr)
    return rows


def fetch_meta(play_id, appstore_id, label, country):
    """Store-level facts for the report header: logo, store rating, total ratings."""
    meta = {"label": label, "country": country}
    if play_id:
        try:
            from google_play_scraper import app as gapp
            a = gapp(play_id, lang="en", country=country)
            meta["play"] = {"id": play_id, "title": a.get("title"), "icon": a.get("icon"),
                            "score": a.get("score"), "ratings": a.get("ratings"),
                            "reviews": a.get("reviews"), "installs": a.get("installs"),
                            "histogram": a.get("histogram"), "version": a.get("version")}
        except Exception as e:
            print(f"  play meta: {e}", file=sys.stderr)
    if appstore_id:
        try:
            d = _get_json(f"https://itunes.apple.com/lookup?id={appstore_id}&country={country}")["results"][0]
            meta["appstore"] = {"id": appstore_id, "title": d.get("trackName"), "icon": d.get("artworkUrl512") or d.get("artworkUrl100"),
                                "score": d.get("averageUserRating"), "ratings": d.get("userRatingCount"),
                                "version": d.get("version")}
        except Exception as e:
            print(f"  appstore meta: {e}", file=sys.stderr)
    icon_url = (meta.get("play") or {}).get("icon") or (meta.get("appstore") or {}).get("icon")
    if icon_url and "googleusercontent.com" in icon_url and "=" not in icon_url.rsplit("/", 1)[-1]:
        icon_url += "=s128"  # small logo keeps the report light
    elif icon_url and "mzstatic.com" in icon_url:
        icon_url = icon_url.replace("512x512", "128x128")
    if icon_url:
        try:
            import base64
            req = urllib.request.Request(icon_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                ctype = r.headers.get("Content-Type", "image/png").split(";")[0]
                meta["icon_data"] = f"data:{ctype};base64," + base64.b64encode(r.read()).decode()
        except Exception as e:
            print(f"  icon: {e}", file=sys.stderr)
    return meta


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("term")
    s.add_argument("--country", default="in")
    f = sub.add_parser("fetch")
    f.add_argument("--label", required=True, help="Short app name used in the report")
    f.add_argument("--play", help="Google Play app id, e.g. com.example.app")
    f.add_argument("--appstore", help="App Store numeric id")
    f.add_argument("--country", default="in")
    f.add_argument("--langs", default="en", help="Play review languages, comma-separated (e.g. en,hi)")
    f.add_argument("--count", type=int, default=2000, help="Play reviews to fetch in total")
    f.add_argument("--out", required=True)
    m = sub.add_parser("meta", help="only fetch store details and logo")
    m.add_argument("--label", required=True)
    m.add_argument("--play")
    m.add_argument("--appstore")
    m.add_argument("--country", default="in")
    m.add_argument("--out", required=True, help="path of the .meta.json to write")
    a = ap.parse_args()

    if a.cmd == "meta":
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(fetch_meta(a.play, a.appstore, a.label, a.country), fh, indent=2)
        print(f"Wrote {a.out}")
        return

    if a.cmd == "search":
        import urllib.parse  # noqa: F401  (used in search)
        search(a.term, a.country)
        return
    import urllib.parse  # noqa: F401
    rows = []
    if a.play:
        rows += fetch_play(a.play, a.label, a.country, [l.strip() for l in a.langs.split(",") if l.strip()], a.count)
    if a.appstore:
        rows += fetch_appstore(a.appstore, a.label, a.country)
    if not rows:
        sys.exit("No reviews fetched. Check the app ids and your network.")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} reviews to {a.out}")
    meta = fetch_meta(a.play, a.appstore, a.label, a.country)
    meta_path = os.path.splitext(a.out)[0] + ".meta.json"
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    print(f"Wrote store details and logo to {meta_path}")


if __name__ == "__main__":
    import urllib.parse  # noqa: F401
    main()
