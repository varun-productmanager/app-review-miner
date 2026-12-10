# Tagging reviews

One JSON object per review, one per line, in `work/tags/<batch>.jsonl`:

```json
{"id": "r00412", "themes": ["payments.debited-not-credited", "support.unreachable"], "sentiment": "neg", "severity": 3, "competitors": ["PhonePe"], "switch": "to", "request": null}
```

| Field | Values | Rule |
|---|---|---|
| `id` | from the batch | Copy exactly. Tag every review in the batch, even unclear ones. |
| `themes` | 0–3 slugs | What the review is *about*. Most specific theme that fits. Empty list for reviews with no content ("ok", "hmm", random text). |
| `sentiment` | `pos`, `neg`, `mixed`, `neutral` | From the text, not the stars. A 5★ "good but cashback never came" is `mixed`. |
| `severity` | 0–3 | 0 none · 1 annoyance · 2 blocks a task or costs time · 3 money lost or stuck, account blocked, trust broken |
| `competitors` | list of names | Any other app named. Normalise spelling ("phone pe" → "PhonePe", "gpay"/"google pay" → "Google Pay"). |
| `switch` | `to`, `from`, `considering`, `null` | `to`: they left / are leaving for the named competitor. `from`: they came from it. `considering`: threatening to leave. |
| `request` | short string or null | A concrete feature or change they ask for, in your words, ≤ 10 words ("export statement as PDF"). |

## Rules that keep the numbers honest

1. **Tag what's written, not what's likely.** "Not working" with nothing else is `app.not-working-unspecified`, not a guess at a crash.
2. **Theme ≠ sentiment.** Praise themes start with `praise.` (e.g. `praise.fast-settlement`). Complaints use the area slug. One review can have both.
3. **One fix per theme.** If two reviews would need different fixes, they're different themes. "OTP not received" and "OTP expired too fast" are different.
4. **Mechanism over emotion.** "Worst app, fraud company" → look for *why*. If there's no why, `trust.fraud-accusation-unspecified`.
5. **Stars can lie.** Plenty of Indian reviewers give 5★ with a complaint, or 1★ by mistake with praise. Tag the text; the stars stay as data.
6. **Developer reply bait.** "Please call me", phone numbers, ticket numbers → still tag the issue; never repeat the number.
7. **Spam and off-topic** (ads, other app's review, gibberish): themes `["other.spam"]`.
8. **Reuse first.** Keep a running theme list; invent a new slug only if no existing one gives the same fix. Format: `area.specific-problem`, lowercase, hyphens.

## Quality check after the first 2 batches
- Any theme with 1–2 reviews that's really a variant of another? Merge.
- Any theme holding two fixes? Split.
- More than ~15% `not-working-unspecified`? Read again more carefully; there's often a cue (a screen, a step, an amount).
- Re-write the earlier tag files with the final slugs before running `stats.py`.
