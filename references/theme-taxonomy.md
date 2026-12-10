# Theme taxonomy

Start from these areas; create specific slugs inside them as the reviews demand. The list of *specific* themes below is a head start, not a limit. Format `area.specific-problem`.

## Areas (generic, any app)

| Area | Covers |
|---|---|
| `onboarding` | signup, first-run, permissions, tutorial, account creation |
| `login` | OTP, password, PIN, biometrics, logout loops, device change |
| `kyc` | identity and document verification, video KYC, rejections |
| `payments` | paying, receiving, failures, pending, limits, refunds |
| `settlement` | money reaching the merchant/bank account, timing, holds |
| `pricing` | fees, charges, subscription, hidden costs, MDR |
| `rewards` | cashback, coupons, points, referral bonuses |
| `credit` | loans, BNPL, credit line, EMI, eligibility, interest, recovery calls |
| `support` | reaching a human, response time, chatbot loops, ticket closed without fix |
| `app` | crashes, slowness, bugs, updates breaking things, battery, storage, ads |
| `ux` | confusing screens, can't find X, language options, too many steps |
| `feature` | missing or wanted capability (also use `request`) |
| `hardware` | devices the app depends on: QR standee, soundbox, POS, card machine |
| `trust` | fraud fears, scams, data/privacy worries, "money stuck" anger, account blocked |
| `notifications` | spam, too many SMS/push, missing alerts |
| `praise` | what works: `praise.easy-to-use`, `praise.fast-settlement`, `praise.helpful-support`… |
| `other` | `other.spam`, `other.off-topic` |

## Specific themes common in Indian apps (use when they fit)

- `payments.debited-not-credited` — money left the account, service/recipient didn't get it (recharge, bill, transfer)
- `payments.upi-pending` — stuck in pending/processing
- `payments.refund-delayed` — refund promised, not received (often with "5–7 working days")
- `payments.upi-limit` — daily/transaction limit hit or unexplained
- `payments.qr-scan-fails` — scanner won't read, wrong merchant name shown
- `settlement.delayed` — merchant money not in bank on time
- `settlement.on-hold` — funds held, account under review
- `login.otp-not-received` — OTP SMS late or never (note telecom if mentioned)
- `login.device-binding` — SIM/device change locks the user out
- `kyc.rejected-no-reason`, `kyc.stuck-in-review`, `kyc.repeat-asks`
- `credit.loan-rejected-no-reason`, `credit.hidden-charges`, `credit.recovery-harassment`, `credit.limit-reduced`
- `rewards.cashback-not-credited`, `rewards.scratch-card-worthless`
- `support.unreachable`, `support.bot-loop`, `support.ticket-closed-unresolved`, `support.language-barrier`
- `hardware.soundbox-not-announcing`, `hardware.soundbox-battery`, `hardware.device-not-delivered`
- `app.slow-after-update`, `app.crash-on-open`, `app.too-many-ads`, `app.forced-update`
- `trust.account-blocked`, `trust.fraud-accusation-unspecified`, `trust.scam-call-impersonation`
- `ux.language-not-available`, `ux.too-many-steps`, `ux.cant-find-history`

## Naming rules
- Name the **user's problem**, not your org chart: `settlement.delayed`, not `ops.settlement-team`.
- Specific enough to assign to one team and one fix.
- Don't encode sentiment in a complaint slug (`payments.bad` ✗).
- Keep praise symmetrical where possible (`settlement.delayed` ↔ `praise.fast-settlement`) so you can compare apps on both sides.
