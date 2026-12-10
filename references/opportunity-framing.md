# From themes to decisions

Every top theme should leave the report as one of four things.

## 1. Fix (a problem with drag)
Write it as: **problem → mechanism → fix → how you'll know.**
> *Settlement delayed* → merchants expect money by next morning; it arrives after 2 days with no status → show expected settlement time on each payment and push a "settled" alert → share of `settlement.delayed` reviews and support tickets on settlement both fall within 2 releases.

- Prefer fixes that remove the uncertainty, not just the delay. A lot of anger in reviews is about **not knowing** (pending with no ETA, refund with no date, KYC "in review" for days). Status, ETA and an honest message often cut drag before the underlying fix ships.
- Size it: rating drag tells you the upside in stars; share tells you how many people it touches.

## 2. Opportunity (a need people express)
From `request` fields, "I wish", "please add", and what users praise competitors for.
> Merchants ask for "daily collection summary on WhatsApp" → a job-to-be-done: *close the day knowing what came in* → test with a fake-door or a pilot.

Treat requests as hypotheses. Group them by the job behind them, not by the literal feature asked.

## 3. Protect (praise)
Praise themes are what users would miss. Name them so nobody "improves" them away, and use the users' words in marketing and store listings.

## 4. Check elsewhere
When reviews raise a question they can't answer (how many users? since when exactly? which bank?), say which data source would answer it. See `review-biases.md`.

## Experiments
Give 1–2 experiments with a single primary metric and a guardrail:
- **What changes**, **for whom**, **metric**, **guardrail**, **minimum run time**.
> Show "Money will reach your bank by 10 AM tomorrow" on every payment receipt, for 50% of new merchants for 3 weeks. Metric: settlement-related support contacts per 1,000 merchants. Guardrail: no rise in "where is my money" reviews.

## Competitor gap matrix
For each shared theme compare share and avg ★ across apps:

| Theme | You | Competitor A | Competitor B | Read |
|---|---|---|---|---|
| settlement.delayed | 9% | 3% | 4% | **Gap** — they're faster or communicate better |
| praise.easy-to-use | 30% | 12% | 15% | **Moat** — protect and market it |

Only call a gap when the difference is large (roughly ≥ 2× and ≥ 3 points) and both sides have enough tagged reviews.
