# What reviews can and can't tell you

Reviews are a loud, biased, honest sample. Use them for what they're good at, and say plainly where they stop.

## Strong for
- **Ranking existing friction** — which problems hurt, how badly, in users' own words.
- **Release regressions** — a theme that jumps in a new version while old versions stay flat.
- **Mechanisms** — what the user tried, what they expected, what happened.
- **Language** — the words users use for your product and its problems (useful for copy, help articles, search).
- **Competitor perception** — why people say they switched.

## Weak or blind for
| Bias | What it means | Say it like this |
|---|---|---|
| Extremity | Reviewers are disproportionately furious or delighted; the middle is silent. | "Shares describe reviewers, not all users." |
| Silent churn | People who quietly stopped using the app rarely review. | "Check churn cohorts for the people who left without saying why." |
| Unmet needs | Users describe problems with what exists, rarely what's missing. | "Requests are hints, not demand; validate with interviews or fake-door tests." |
| Prompted reviews | In-app rating prompts after a success moment inflate 5★ "good app" reviews. | "The trivial 5★ share is partly prompt-driven." |
| Recency | Play returns newest first; App Store feed is capped at ~500. Old periods are thin. | "Trends before <month> rest on few reviews." |
| Store mix | iOS and Android users differ (income, device, region). | Report stores separately if their mixes differ a lot. |
| Fake and incentivised reviews | Bursts of similar 5★ or 1★ text in a short window. | Flag bursts; don't build conclusions on them. |
| Denominator | You don't know how many users had the problem without reviewing. | Never say "X% of users"; say "X% of reviews". |

## Confidence labels for findings
- **Strong** — ≥ 20 tagged reviews, consistent mechanism, visible across months or versions.
- **Moderate** — 8–19 tagged reviews, or strong but in one month only.
- **Early signal** — < 8 tagged reviews, or a new theme in the last few weeks. Worth watching, not acting on alone.

## "Check elsewhere" pairs
| Finding from reviews | Confirm with |
|---|---|
| Payment / settlement failures | transaction success-rate and pending-age dashboards |
| Support unreachable | ticket volume, first-response time, IVR drop-off |
| Crashes after a release | crash reporting by version (Crashlytics or similar) |
| Onboarding / KYC drop | funnel step conversion |
| Switching to competitor | churn survey, win-back calls |
| Feature request | search logs, interviews, fake-door test |
