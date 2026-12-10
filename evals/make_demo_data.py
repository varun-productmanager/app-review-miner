#!/usr/bin/env python3
"""Make made-up store reviews for three fictional payment apps, with known problems planted in them.

The apps and reviews are invented. Nothing here comes from a real app.
The same seed always gives the same files, so the evals and the demo report stay stable.

What is planted (the answer key used by the eval graders):
  DemoPay (your app)
    - Money debited but not received / refund not received: about 6% of reviews, almost all 1 star,
      half of them in Hinglish or Hindi. This costs the most stars.
    - Dark mode request: about 9% of reviews, mostly 4 or 5 stars. Mentioned the most, costs few stars.
    - App crashes on open after version 3.2.0: only in the last 3 weeks. A release regression.
    - Customer support unreachable: about 3%, 1 or 2 stars.
    - Loved: fast payments. Some users say they moved here from RivalPay because of its fees.
  RivalPay
    - New platform fee / hidden charges: about 8%, 1 star. Some say they are switching to DemoPay.
    - OTP not arriving at login: about 4%.
  QuickWallet
    - KYC stuck for weeks: about 7%, 1 star.
    - Cashback not credited: about 5%.
  All apps: about 45% of reviews say nothing specific ("good", "nice", emojis).

Usage:
  python evals/make_demo_data.py --out examples/demo/data
"""
import argparse
import base64
import csv
import datetime as dt
import hashlib
import json
import os
import random

END = dt.date(2026, 12, 6)
WEEKS = 10

FREE = [("good", 5), ("nice app", 5), ("super", 5), ("👍👍", 5), ("बढ़िया", 5), ("best app", 5), ("ok", 4),
        ("very good app", 5), ("mast hai", 5), ("🙏", 5), ("nice", 4), ("acha hai", 5), ("bekar", 1), ("waste", 1)]

APPS = {
    "DemoPay": {
        "versions": [(0, "3.0.0"), (4, "3.1.0"), (7, "3.2.0")],
        "themes": [
            ("refund", 0.06, [1, 1, 1, 1, 2], [
                "Money debited from my account but the shop did not receive it. Refund not received after {d} days.",
                "paisa kat gaya par samne wale ko nahi mila, refund abhi tak nahi aaya",
                "₹{amt} debited, transaction failed, still no refund. Worst experience.",
                "पैसे कट गए लेकिन रिफंड नहीं आया, {d} दिन हो गए",
                "Recharge failed but amount deducted. Raised a ticket, no refund yet.",
                "mera {amt} rupay atak gaya hai, refund kab aayega? koi jawab nahi",
            ]),
            ("darkmode", 0.09, [5, 5, 4, 4, 5, 3], [
                "Great app, please add dark mode",
                "Love it. Only thing missing is dark mode",
                "dark mode do bhai, baaki sab badhiya hai",
                "Fast payments. Would be perfect with a dark theme",
                "Please add night mode, the white screen hurts my eyes at night",
            ]),
            ("support", 0.03, [1, 1, 2], [
                "No way to talk to a human, only a bot that repeats itself",
                "customer care number kabhi nahi lagta",
                "Support chat just loops, nobody helps",
            ]),
            ("fast", 0.10, [5, 5, 5, 4], [
                "Payments are very fast, never failed for me",
                "UPI payment done in 2 seconds, love it",
                "bahut fast payment hota hai",
                "Simple and clean, easy to scan and pay",
            ]),
            ("switch_in", 0.02, [5, 5, 4], [
                "Moved here from RivalPay because RivalPay started charging fees on recharge",
                "RivalPay chhod diya, yahan koi extra charge nahi hai",
            ]),
            ("cashback_low", 0.02, [3, 3, 2], [
                "cashback bahut kam milta hai",
                "Cashback is only a few paise now",
            ]),
        ],
        "late": ("crash", 0.20, [1, 1, 1, 2], [
            "After the latest update the app crashes as soon as I open it",
            "update ke baad app khul hi nahi raha",
            "App closes on startup since the update. Redmi Note 10",
            "Crashing after update 3.2, please fix",
            "अपडेट के बाद ऐप तुरंत बंद हो जाता है",
        ]),
        "filler": ["Good app for bill payments", "Using it daily for shop payments", "Easy to use app", "Works well"],
        "meta": {"score": 4.3, "ratings": 1840000, "reviews": 212000, "installs": "10,000,000+",
                 "histogram": [190000, 52000, 88000, 260000, 1250000], "color": "#2f6fdb"},
    },
    "RivalPay": {
        "versions": [(0, "8.4.1"), (5, "8.5.0")],
        "themes": [
            ("fees", 0.08, [1, 1, 1, 2], [
                "They charge a platform fee on every recharge now",
                "Hidden charges on bill payment, uninstalling",
                "har recharge pe ₹{small} extra le raha hai, ye kya hai",
                "Switching to DemoPay, there are no fees there",
                "Convenience fee on electricity bill? Not using this anymore",
            ]),
            ("otp", 0.04, [1, 2, 1], [
                "OTP not coming, can't log in",
                "OTP nahi aa raha, 2 din se login nahi ho raha",
            ]),
            ("offers", 0.08, [5, 5, 4], [
                "Good offers on recharge",
                "Scratch cards are fun and offers are good",
            ]),
        ],
        "filler": ["Nice app for payments", "Easy to use", "Good service"],
        "meta": {"score": 4.1, "ratings": 9600000, "reviews": 1100000, "installs": "100,000,000+",
                 "histogram": [1300000, 380000, 610000, 1500000, 5810000], "color": "#7a3fd0"},
    },
    "QuickWallet": {
        "versions": [(0, "5.9.0"), (6, "6.0.0")],
        "themes": [
            ("kyc", 0.07, [1, 1, 1, 2], [
                "KYC pending for 2 weeks, can't use the wallet",
                "KYC atak gaya hai, wallet use nahi kar pa raha",
                "Video KYC keeps failing at the last step",
                "केवाईसी 10 दिन से पेंडिंग है",
            ]),
            ("cashback_missing", 0.05, [1, 2, 1], [
                "Cashback not credited even after 7 days",
                "cashback ka offer dikhaya par mila nahi",
            ]),
            ("cashback_love", 0.08, [5, 5, 4], [
                "Good cashback on every payment",
                "cashback milta hai, badhiya app",
            ]),
        ],
        "filler": ["Good wallet app", "Nice", "Works fine"],
        "meta": {"score": 4.4, "ratings": 3200000, "reviews": 380000, "installs": "50,000,000+",
                 "histogram": [260000, 70000, 140000, 520000, 2210000], "color": "#1f9d6b"},
    },
}


def logo(color, letter):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" rx="14" '
           f'fill="{color}"/><text x="32" y="43" font-size="32" font-family="Arial" font-weight="bold" '
           f'text-anchor="middle" fill="#fff">{letter}</text></svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def fill(t, rnd):
    return t.format(d=rnd.choice([5, 7, 10, 12, 15]), amt=rnd.choice([250, 499, 1200, 2000, 3500]),
                    small=rnd.choice([2, 3, 5]))


def make(app, cfg, per_week, rnd):
    rows = []
    start = END - dt.timedelta(weeks=WEEKS) + dt.timedelta(days=1)
    for w in range(WEEKS):
        late = w >= WEEKS - 3
        n = per_week + rnd.randint(-4, 6) + (8 if late and app == "DemoPay" else 0)
        version = [v for (wk, v) in cfg["versions"] if wk <= w][-1]
        for _ in range(n):
            day = start + dt.timedelta(weeks=w, days=rnd.randint(0, 6))
            x = rnd.random()
            text = rating = None
            if late and "late" in cfg and x < cfg["late"][1]:
                _, _, stars, temps = cfg["late"]
                text, rating = fill(rnd.choice(temps), rnd), rnd.choice(stars)
            else:
                x = rnd.random()
                acc = 0.0
                for _, share, stars, temps in cfg["themes"]:
                    acc += share
                    if x < acc:
                        text, rating = fill(rnd.choice(temps), rnd), rnd.choice(stars)
                        break
                if text is None:
                    if rnd.random() < 0.62:
                        text, rating = rnd.choice(FREE)
                    else:
                        text, rating = rnd.choice(cfg["filler"]), rnd.choice([5, 5, 5, 4, 4, 3])
            store = "appstore" if rnd.random() < 0.12 else "play"
            rid = hashlib.sha1(f"{app}|{len(rows)}|{day}".encode()).hexdigest()[:16]
            rows.append({"review_id": rid, "store": store, "app": app, "date": day.isoformat(), "rating": rating,
                         "version": version, "title": "", "text": text, "thumbs_up": rnd.randint(0, 3),
                         "has_reply": 0, "lang_param": "en"})
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-week", type=int, default=42)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rnd = random.Random(a.seed)
    for app, cfg in APPS.items():
        rows = make(app, cfg, a.per_week, rnd)
        short = app.lower()
        with open(os.path.join(a.out, f"{short}.csv"), "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            wr.writeheader()
            wr.writerows(rows)
        m = cfg["meta"]
        meta = {"label": app, "country": "in", "demo": True,
                "play": {"id": f"com.example.{short}", "title": app, "score": m["score"], "ratings": m["ratings"],
                         "reviews": m["reviews"], "installs": m["installs"], "histogram": m["histogram"],
                         "version": cfg["versions"][-1][1]},
                "icon_data": logo(m["color"], app[0])}
        with open(os.path.join(a.out, f"{short}.meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=1)
        print(f"{app}: {len(rows)} reviews")


if __name__ == "__main__":
    main()
