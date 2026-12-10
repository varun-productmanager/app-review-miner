# App Review Miner

**Your users are already telling you what to fix. This skill reads all of it.**

A Claude skill for product managers. Give it your app and your top 3 competitors. It downloads their latest Google Play and App Store reviews, reads them (including Hinglish, Hindi and other Indian languages), and gives you a one-file HTML report: what is pulling each app's rating down, what changed week by week, what users say in their own words, and the top things to change in your app compared with the others.

Built India-first. It works for any app in any country.

## What makes it different

Most "summarise my reviews" tools count mentions. That ranks problems by how loud they are, not by how much they hurt.

| Most review tools | App Review Miner |
|---|---|
| Ranks problems by number of mentions | Ranks problems by **stars lost**: how much higher the rating would be if the people with that problem rated like everyone else |
| Treats "paisa kat gaya par recharge nahi hua" as noise or mistranslates it | Reads Hinglish and Indian languages natively, with a guide to money and payments slang |
| Counts "good app 👍" as feedback | Counts it, but sets it aside and tells you how many reviews actually said something |
| Gives one app's dashboard | A tab per app and a side-by-side comparison with up to 3 competitors |
| Numbers guessed by a language model | Every number comes from a script; the model only reads and sorts reviews |
| Presents review shares as user shares | Says plainly what reviews can and cannot tell you |

A typical finding: the most mentioned request ("please add dark mode") often comes from people who still give 4 or 5 stars, while a less mentioned problem ("money debited, recharge failed") is 1 star almost every time. The second one is what to fix first.

## What the report shows

**One tab per app**, your app first:
- Logo, store rating and total ratings
- How many reviews the report rests on: all ratings, written reviews, the latest ones read, those that said something specific, those read one by one. Hover over the star bars for exact counts.
- What is pulling the rating down, by problem area
- Week by week: review volume and the share of 1 and 2 star reviews, with thin weeks faded out
- The top problems in users' own words, with quotes translated and the original kept
- What users like, and what they ask for

**A comparison and summary tab**:
- A scoreboard of all apps
- Problem areas side by side, marking where each app is worst and best
- The top 2 to 5 things to change in your app
- Where competitors are weak, and where to be careful
- What reviews cannot tell you

The report is written in plain words, for anyone in the company to read.

## Install

**Claude Code**
```bash
git clone https://github.com/varun-productmanager/app-review-miner ~/.claude/skills/app-review-miner
pip install google-play-scraper   # only needed for Google Play reviews
```

**Claude.ai**: download this repo as a ZIP and upload it under Settings, Capabilities, Skills. Claude.ai's sandbox usually cannot reach the app stores, so fetch reviews locally with `scripts/fetch_reviews.py` and upload the CSVs, or use a Play Console export.

## Use it

Ask something like:

> What are users complaining about in our app? Compare us with our top competitors.

The skill first asks for your app, your top 3 competitors, the country and any specific question. Then it runs:

```
fetch_reviews.py   download reviews, store rating, total ratings and logo (no reviewer names)
prepare.py         clean, set aside empty reviews, detect language, sample for reading
(Claude)           reads and tags each sampled review: problem, severity, competitor mentioned, request
stats.py           exact shares, stars lost, problem areas, weekly trend, versions, competitors
build_report.py    the tabbed HTML report
```

## Where the reviews come from

| Source | How | Note |
|---|---|---|
| Apple App Store | Apple's public customer reviews feed | About the 500 most recent reviews per country |
| Google Play | The open-source [google-play-scraper](https://github.com/JoMingyu/google-play-scraper) | Google has no official API for other apps' reviews. Scraping may conflict with Google Play's terms; you decide whether to use it. For your own app, the Play Console export is the clean alternative. |
| Your own file | Any CSV with rating, date, text | Play Console, Appbot, support tools |

Reviewer names are never stored or quoted.

## How the numbers work

- **Sampling.** A few hundred reviews per app are read one by one. Low ratings are over-sampled (at least 35%) so even a well-rated app yields enough complaints, then everything is weighted back to the real star mix.
- **Stars lost** = share of reviews with the problem × (average stars of everyone else − average stars of those reviews).
- **Weekly trend.** Weeks with fewer than 30 reviews are faded and left out of "what changed".
- **Confidence.** A problem seen in 20 or more reviews read is solid, 8 to 19 is a clear pattern, fewer is an early signal.

## Honest limits

- Shares describe reviewers, not all users. People who quietly leave never write a review.
- Google Play returns only the most recent reviews, so the weekly view covers the last few weeks well and older periods thinly.
- Reviews show problems with what exists. They rarely show what is missing. Treat requests as ideas to test, not demand.

## Files

```
SKILL.md                    the workflow Claude follows
scripts/
  fetch_reviews.py          search app ids, fetch reviews and store details
  prepare.py                clean, language hints, empty-review filter, sampling
  stats.py                  weighted shares, stars lost, areas, weekly trend
  build_report.py           tabbed HTML report
references/
  tagging.md                how to tag a review
  theme-taxonomy.md         problem areas and common themes in Indian apps
  vernacular.md             reading Hinglish and Indian-language reviews
  review-biases.md          what reviews over- and under-represent
  opportunity-framing.md    turning findings into fixes, opportunities and tests
```

## More skills for PMs

[user-mind](https://github.com/varun-productmanager/user-mind) (run a top complaint's screen through it next),
[feature-abuse-review](https://github.com/varun-productmanager/feature-abuse-review),
[india-payment-failure-matrix](https://github.com/varun-productmanager/india-payment-failure-matrix),
[regulation-to-backlog](https://github.com/varun-productmanager/regulation-to-backlog)

## Contributing

Found a theme the taxonomy misses, a slang phrase it misreads, or a better way to show a number? Open an issue or PR.

## License

MIT
