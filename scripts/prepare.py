#!/usr/bin/env python3
"""Clean review CSVs, profile them, and cut a stratified sample into batches for tagging.

Usage
  python prepare.py data/*.csv --out work --sample 400 --batch 80

Writes
  work/clean.csv        all reviews, de-duplicated, with lang_hint, words, trivial, month
  work/profile.json     per app: counts, rating mix, by month, by version, language mix, trivial share
  work/batches/*.jsonl  the sample to tag, one review per line (id, app, rating, version, date, text)

Sampling: per app, non-trivial reviews are sampled in proportion to their star rating mix
(so shares stay representative), with a floor (default 35%) for 1–2★ reviews so problems in well-rated apps are
still read in depth. stats.py re-weights everything back to the real mix. Trivial reviews ("good", "nice app 👍") are counted but not tagged.
Standard library only.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import random
import re
from collections import Counter, defaultdict

SCRIPTS = [
    ("devanagari", 0x0900, 0x097F), ("bengali", 0x0980, 0x09FF), ("gurmukhi", 0x0A00, 0x0A7F),
    ("gujarati", 0x0A80, 0x0AFF), ("odia", 0x0B00, 0x0B7F), ("tamil", 0x0B80, 0x0BFF),
    ("telugu", 0x0C00, 0x0C7F), ("kannada", 0x0C80, 0x0CFF), ("malayalam", 0x0D00, 0x0D7F),
]
# Common romanised Hindi/Hinglish words. Two or more hits => hinglish.
HINGLISH = set("""
hai hain nahi nhi nahin nai kya kyu kyun kab kaise kaisa kuch koi mera meri mere mujhe hum
humko tum aap apna apni paisa paise paisey rupay rupaye kat kata kaat gaya gayi gaye raha rahi
rahe tha thi the hota hoti hua hui karo karna karta karte kiya kiye diya liya mil mila mile
milta milega bhi bahut bohot bhut accha acha achha bekar bakwas faltu jaldi abhi tak se ko ka
ki ke par pe aur ya lekin magar wapas vapas bhai yaar ji sahab dukaan dukan kar ho hoga sab
sabse jab tab phir fir baar bar din hafte mahine shikayat paresan pareshan dikkat samasya
""".split())
# Words that carry no specific content on their own ("very good app", "super", "बहुत अच्छा").
# A review made only of these (≤ 8 words) is "trivial": counted, not tagged.
GENERIC = set("""
very so too v vry veri super supar suppar nice nyc nise good gud goood gd best bst excellent excelent
exlent awesome awsome osm ossam osam great grt ok okay oki okk fine wow amazing helpful useful bad
worst poor waste bekar bakwas faltu ghatiya accha acha achha achchha acchi achi ache acche achhe badhiya badiya mast khub nicee goodd
thanks thank thanku thankyou you app aap apps application service services sarvice sarvis experience
performance one working work works hai he h hain bahut bohot bahot bhut bhot bht bhaut is it its
it's this the a an and my for me i like love liked nice. fantastic superb perfect top number no 1
mind blowing outstanding wonderful beautiful smooth easy use simple fast sir ji jai hind
with to of in very.good really much
बहुत बहुत ही अच्छा अच्छी अच्छे बढ़िया बढ़िया बेकार बकवास घटिया खराब ऐप एप है हैं सुपर नाइस गुड
बेस्ट शानदार धन्यवाद एप्लीकेशन सर्विस सेवा ठीक मस्त
""".split())
TOKEN = re.compile(r"[\w\u0900-\u0DFF']+")


def app_name_words(label):
    toks = [t.lower() for t in TOKEN.findall(label)]
    words = set(toks) | {"".join(toks)} | {a + b for a, b in zip(toks, toks[1:])}
    words |= {t[:-1] for t in toks if len(t) > 4}  # common misspellings drop the last letter
    return frozenset(words)


def is_trivial(text, app_words=frozenset()):
    """app_words: words from the app's own name ("good paytm app" says nothing specific either)."""
    toks = [t.lower() for t in TOKEN.findall(text)]
    if not toks:
        return True  # empty, emoji or punctuation only
    if len(toks) > 8:
        return False
    return all(t in GENERIC or t in app_words for t in toks)


def lang_hint(text):
    counts = Counter()
    for ch in text:
        cp = ord(ch)
        for name, lo, hi in SCRIPTS:
            if lo <= cp <= hi:
                counts[name] += 1
                break
    if counts:
        return counts.most_common(1)[0][0]
    words = re.findall(r"[a-z]+", text.lower())
    if not words:
        return "emoji-only" if text.strip() else "empty"
    hits = sum(1 for w in words if w in HINGLISH)
    if hits >= 2 or (hits >= 1 and len(words) <= 4):
        return "hinglish"
    return "english"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sample", type=int, default=400, help="reviews to tag per app")
    ap.add_argument("--batch", type=int, default=80)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--low-floor", type=float, default=0.35,
                    help="minimum share of 1–2★ reviews in the sample (re-weighted later by stats.py)")
    a = ap.parse_args()

    files = []
    for p in a.inputs:
        files += glob.glob(p)
    rows, seen_ids, seen_text = [], set(), set()
    for fp in files:
        with open(fp, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                text = re.sub(r"\s+", " ", (r.get("text") or "")).strip()
                key_id = (r.get("store"), r.get("review_id"))
                key_txt = (r.get("app"), r.get("date"), text.lower())
                if key_id in seen_ids or (text and key_txt in seen_text):
                    continue
                seen_ids.add(key_id)
                seen_text.add(key_txt)
                try:
                    rating = int(float(r.get("rating") or 0))
                except ValueError:
                    continue
                if not 1 <= rating <= 5:
                    continue
                full = (r.get("title", "") + ". " + text).strip(". ") if r.get("title") else text
                r.update({
                    "text": full,
                    "rating": rating,
                    "lang_hint": lang_hint(full),
                    "words": len(full.split()),
                    "trivial": 1 if is_trivial(full, app_name_words(r.get("app", ""))) else 0,
                    "month": (r.get("date") or "")[:7],
                })
                rows.append(r)

    os.makedirs(os.path.join(a.out, "batches"), exist_ok=True)
    for f in glob.glob(os.path.join(a.out, "batches", "*.jsonl")):
        os.remove(f)
    # stable short ids: the same review keeps its id across re-runs, so tags stay valid
    for r in rows:
        key = f'{r.get("store")}|{r.get("review_id")}|{r["app"]}'
        r["id"] = "r" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:9]
    fields = ["id", "review_id", "store", "app", "date", "month", "rating", "version", "lang_hint",
              "words", "trivial", "thumbs_up", "has_reply", "text"]
    with open(os.path.join(a.out, "clean.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    profile = {}
    by_app = defaultdict(list)
    for r in rows:
        by_app[r["app"]].append(r)
    rng = random.Random(a.seed)
    for app, rs in by_app.items():
        n = len(rs)
        rc = Counter(r["rating"] for r in rs)
        months = Counter(r["month"] for r in rs if r["month"])
        versions = Counter(r["version"] for r in rs if r["version"])
        profile[app] = {
            "reviews": n,
            "stores": dict(Counter(r["store"] for r in rs)),
            "avg_rating": round(sum(r["rating"] for r in rs) / n, 2),
            "rating_mix": {k: rc.get(k, 0) for k in range(1, 6)},
            "date_range": [min(r["date"] for r in rs if r["date"]), max(r["date"] for r in rs if r["date"])],
            "by_month": dict(sorted(months.items())),
            "top_versions": dict(versions.most_common(8)),
            "language_mix": dict(Counter(r["lang_hint"] for r in rs).most_common()),
            "trivial_share": round(sum(r["trivial"] for r in rs) / n, 3),
            "trivial_by_rating": {k: sum(1 for r in rs if r["trivial"] and r["rating"] == k) for k in range(1, 6)},
        }
        # stratified sample of non-trivial reviews
        pool = [r for r in rs if not r["trivial"]]
        target = min(a.sample, len(pool))
        strata = defaultdict(list)
        for r in pool:
            strata[r["rating"]].append(r)
        alloc = {k: round(target * len(v) / len(pool)) for k, v in strata.items()} if pool else {}
        low = strata.get(1, []) + strata.get(2, [])
        floor = int(a.low_floor * target)
        low_alloc = alloc.get(1, 0) + alloc.get(2, 0)
        if low and low_alloc < floor:
            extra = min(floor, len(low)) - low_alloc
            for k in (1, 2):
                if strata.get(k):
                    alloc[k] = alloc.get(k, 0) + round(extra * len(strata[k]) / len(low))
            high = sorted((k for k in alloc if k >= 3), key=lambda k: -alloc[k])
            over = sum(alloc.values()) - target
            for k in high:
                cut = min(over, alloc[k] // 2)
                alloc[k] -= cut
                over -= cut
        sample = []
        for k, v in strata.items():
            sample += rng.sample(v, min(alloc.get(k, 0), len(v)))
        rng.shuffle(sample)
        profile[app]["sampled"] = len(sample)
        profile[app]["sample_rating_mix"] = dict(sorted(Counter(r["rating"] for r in sample).items()))
        profile[app]["sample_weights"] = {
            str(k): round((len(strata[k]) / len(pool)) / (sum(1 for s in sample if s["rating"] == k) / len(sample)), 3)
            for k in strata if any(s["rating"] == k for s in sample)} if sample else {}
        slug = re.sub(r"[^a-z0-9]+", "-", app.lower()).strip("-")
        for bi in range(0, len(sample), a.batch):
            with open(os.path.join(a.out, "batches", f"{slug}_{bi // a.batch + 1:02d}.jsonl"), "w", encoding="utf-8") as fh:
                for r in sample[bi:bi + a.batch]:
                    fh.write(json.dumps({"id": r["id"], "app": app, "rating": r["rating"], "version": r["version"],
                                         "date": r["date"], "text": r["text"][:700]}, ensure_ascii=False) + "\n")

    with open(os.path.join(a.out, "profile.json"), "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=2, ensure_ascii=False)
    for app, p in profile.items():
        print(f"{app}: {p['reviews']} reviews, ★{p['avg_rating']}, trivial {p['trivial_share']:.0%}, "
              f"sampled {p['sampled']} → {p['sample_rating_mix']}, languages {p['language_mix']}")
    print(f"Batches in {os.path.join(a.out, 'batches')}")


if __name__ == "__main__":
    main()
