---
name: app-review-miner
description: Turns Google Play and App Store reviews into product decisions. Fetches public reviews for any app (and its competitors), reads them natively in English, Hinglish, Hindi and other Indian languages, tags themes, and ranks problems by rating drag — how many stars each one actually costs — not just by mention count. Finds release regressions, rising issues, why users switch to or from competitors, unmet requests, and what users love so you protect it; returns a ranked fix list, opportunities, experiments and an honest note on what reviews can't tell you. Use this whenever someone mentions app reviews, Play Store or App Store reviews or ratings, "what are users complaining about", "why did our rating drop", "what do users say about competitor X", voice of customer from the stores, review mining, review analysis or sentiment, or wants to prioritise fixes from user feedback — even if they never say "mine".
---

# App Review Miner

Users write thousands of reviews telling you what's broken and what they want: at 1 AM, in Hinglish, angry. This skill reads them properly and turns them into decisions a PM can act on.

**What makes it more than "summarise my reviews"**
- **Rating drag, not volume.** A theme in 4% of reviews that drags every one of them to 1★ costs more than a mild gripe in 20%. Rank by stars lost.
- **Exact numbers from scripts, judgement from you.** Scripts fetch, sample and count; you read and tag. Never estimate a count by eye.
- **India-first reading.** "Paisa kat gaya par recharge nahi hua" is a *debited-not-credited* payment failure, not "money cut". Read vernacular natively.
- **Decisions, not a dashboard.** Every finding ends in a fix, an opportunity, a thing to protect, or a question for another data source.
- **Honest about bias.** Reviews over-represent the furious and the delighted and miss quiet churners. Say what the data can't tell.

## Workflow

### 1. Ask first: your app and your top 3 competitors
Before fetching anything, ask the user in one short message (skip what they already told you):
1. **Which is your app?** Name or store link. This gets the first tab and the "what to change" list.
2. **Who are your top 3 competitors?** The comparison tab is the most useful part of the report, so ask even if they only mentioned their own app. If they aren't sure, run `fetch_reviews.py search` on the category and suggest 3 likely ones for them to confirm. If they want no comparison, go ahead with one app.
3. **Which country?** Default India (`in`).
4. **Anything specific you want answered?** For example "why did our rating drop in October" or "what should we build next". Shape the report around it.

Then confirm the exact store listings (search results can include a company's other apps) before fetching.

If the user already has a CSV (Play Console export, Appbot, support tool), use it and skip fetching for that app. Map its columns to: `review_id, store, app, date, rating, version, title, text`.

### 2. Fetch (scripts/fetch_reviews.py)
```bash
pip install google-play-scraper        # only needed for Google Play
python scripts/fetch_reviews.py search "<app name>" --country in      # find ids
python scripts/fetch_reviews.py fetch --label "<Short name>" --play <play.id> --appstore <numeric id> \
    --country in --langs en,hi --count 2000 --out data/<short>.csv
```
- **Google Play** uses the open-source `google-play-scraper`. Google has no official API for other apps' reviews; scraping may conflict with Play's terms. Tell the user once, briefly, and let them choose; their own app's Play Console export is the clean alternative.
- **App Store** uses Apple's public RSS feed: about the 500 most recent reviews per country, no extra packages.
- Fetch `en,hi` for Indian apps: Play's `lang` parameter changes which reviews come back.
- Reviewer names are never stored. Never add them back, and never quote anything that identifies a person (phone numbers, account ids, names inside the text: replace with `[…]`).
- If the network is blocked (e.g. claude.ai sandboxes), ask the user to run the fetch locally and upload the CSV.

### 3. Prepare and sample (scripts/prepare.py)
```bash
python scripts/prepare.py data/*.csv --out work --sample 400 --batch 80
```
It de-duplicates, flags trivial reviews ("good app 👍", counted but not read), detects script/Hinglish, profiles each app (rating mix, months, versions, languages) and writes a stratified sample to `work/batches/`. Read `work/profile.json` first and note anything odd: a sudden month spike, a version with many 1★, a language mix that shifts.

Default 400 tagged reviews per app; drop to 200–250 per competitor. More is rarely worth it: the long tail repeats. The sample over-reads 1–2★ reviews (at least 35%, `--low-floor`) so a well-rated app still yields enough complaints to rank; `stats.py` re-weights back to the real mix. Expect about half of a well-rated app's reviews to be content-free ("good", 👍): that's normal for apps that prompt for ratings, and worth one line in the report.

### 4. Tag (you)
Read `references/tagging.md` (schema and rules), `references/theme-taxonomy.md` (base themes) and, for Indian apps, `references/vernacular.md`. Then tag every review in every batch and write one JSONL line per review to `work/tags/<batch name>.jsonl`.

- Work batch by batch; keep theme names consistent across batches (reuse before inventing).
- After the first 2 batches, review the emergent themes: merge near-duplicates, split anything that holds two different fixes. Then continue.
- When batches are many, you may hand them to subagents with the same reference files and the current theme list, then merge.

### 5. Compute (scripts/stats.py)
```bash
python scripts/stats.py --work work
```
It joins tags to reviews, re-weights the sample to the real rating mix and outputs, per app: share, average rating and **rating drag** per theme, recent-vs-earlier trend, per-version view, competitor and switching counts, and feature requests. Use only these numbers in the report. If a theme was renamed, fix the tag files and re-run rather than adjusting numbers by hand.

### 6. Interpret and write
Read `references/review-biases.md` and `references/opportunity-framing.md`, then write the report below. For each top theme, go back to its `example_ids` in `work/clean.csv` and pick quotes that show the *mechanism* (what happened, what they expected), not just the anger.

**Release regressions:** a theme whose share jumps in the version(s) first seen after a date, while older versions in the same month stay flat, is a regression signal. If only the month moved, say it may be seasonal or an outage instead.

**Competitors:** compare like with like (same country, similar months, same sample size class). A theme where you're worse *and* competitors get praised for it is a gap; one where you're praised and they're criticised is a moat to protect and market.

## Report

Write to a markdown file (and show the summary in chat). Aim for a 7–10 minute read.

```
# What users are telling <App> — <country>, <date range>
_Based on N reviews (Play n1, App Store n2); n tagged in depth. Average ★x.xx._

## In one line
<The single most important finding, with its number.>

## Top problems, ranked by stars lost
| # | Problem | Share of reviews | Avg ★ | Rating drag | Trend |
For each of the top 5: what's happening (mechanism), 2 short quotes (translated if vernacular, original in brackets), who it hits, likely cause, the fix.

## What's rising / release watch
## Why people switch (and to whom)
## What they ask for
## What they love (protect this)
## Competitor gaps            (if competitors were included)
## Do next
1–3 fixes, 1–2 opportunities, 1–2 experiments with a metric, and "check elsewhere" items.
## What reviews can't tell you
## Method
Sample sizes, dates, stores, weighting, theme count, caveats.
```

Rules:
- Every number comes from `stats.json` or `profile.json`. Round shares to whole percent; rating drag to 2 decimals, and explain it once in plain words ("fixing this could lift the average by up to ~0.2★").
- Themes with fewer than ~8 tagged reviews: mention only as "early signals", never in the ranked table.
- Quotes: short (≤ 25 words), verbatim apart from removing personal details, never with a reviewer name.
- Praise themes have negative drag. List them under "What they love", not as problems.
- No regulator or legal citations; if something looks like a compliance issue, say "worth a check with your legal/compliance team".

### The HTML report (default when there are competitors, or when the user wants something to share)
Write `work/findings.json` (schema at the top of `scripts/build_report.py`), then:
```bash
python scripts/fetch_reviews.py meta --label "<label>" --play <id> --appstore <id> --out data/<short>.meta.json   # if fetch didn't already write it
python scripts/build_report.py --work work --data data --findings work/findings.json --out report.html
```
It builds one file with a tab per app (your app first, with its logo) and a final "Comparison and summary" tab. Each app tab shows: store rating and total ratings; how many reviews the report rests on (all ratings, written reviews, the latest ones read, those that said something specific, those read one by one); what is pulling the rating down by problem area; a week-by-week chart; and the top problems in users' words. The summary tab has a scoreboard, problem areas side by side, the top 2 to 5 things to change in your app, where competitors are weak, where to be careful, and what reviews can't tell you.

Writing `findings.json`:
- **Plain words for anyone in the company.** Short sentences. No jargon ("moat", "drag", "NPS"), no decorative symbols or arrows, no em dashes. Say "14 in 100 reviews", not "14% (n=…)".
- Every number you write in the text must match `stats.json`. The script fills in the rest.
- Problems: give `fix` and `measure` only for the user's own app; for competitors, describe and quote.
- `week_note`: only weeks with enough reviews count (the chart fades the rest). Say if the last week is partial. A rise in one week is "check again next week", not a conclusion.
- Quotes: translate first, original in `original`; ≤ 25 words; no names, phone numbers or shop names.

**Next step hook.** If a top problem is a specific screen or flow and the `user-mind` skill is available, offer to run it on that screen.

## Files
- `scripts/fetch_reviews.py` — search ids; fetch Play (optional scraper) and App Store reviews to CSV, no names; store rating, total ratings and logo to `.meta.json`
- `scripts/prepare.py` — clean, profile, trivial filter, language hint, stratified sample into batches
- `scripts/stats.py` — weighted shares, rating drag, problem areas, weekly trend and sharp moves, review counts, versions, competitors, requests
- `references/tagging.md` — the tag schema and tagging rules
- `references/theme-taxonomy.md` — base themes, India-specific ones, naming rules
- `references/vernacular.md` — reading Hinglish and Indian-language reviews, money and payments slang
- `references/review-biases.md` — what reviews over- and under-represent, and how to say so
- `references/opportunity-framing.md` — turning themes into fixes, opportunities, protections and experiments
- `scripts/build_report.py` — the tabbed HTML report from stats + findings.json (logos embedded, one file)
