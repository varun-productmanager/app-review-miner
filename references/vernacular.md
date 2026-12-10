# Reading Indian-language reviews

A large share of reviews of Indian apps are in Hinglish (Hindi in Latin script), Devanagari, or other Indian languages, often with creative spelling. Generic sentiment tools mistranslate them; read them for meaning.

## Common money and payment phrases

| Phrase (as written) | Means | Usually tag |
|---|---|---|
| paisa kat gaya / paise kat gaye / amount deducted | money was debited | `payments.debited-not-credited` if service didn't arrive |
| paisa nahi aaya / payment nahi aaya / credit nahi hua | money didn't arrive | `settlement.delayed` (merchant) or `payments.refund-delayed` |
| recharge nahi hua / bill pay nahi hua | the purchase didn't go through | `payments.debited-not-credited` |
| pending dikha raha hai / processing me hai | shows pending | `payments.upi-pending` |
| refund kab aayega / wapas nahi aaya | when will refund come / not returned | `payments.refund-delayed` |
| account band / block kar diya | account closed / blocked | `trust.account-blocked` |
| KYC reject ho gaya / KYC nahi ho raha | KYC rejected / not completing | `kyc.*` |
| OTP nahi aa raha | OTP not arriving | `login.otp-not-received` |
| customer care se baat nahi hoti / call nahi lagta | can't reach support | `support.unreachable` |
| baar baar / bar bar | again and again (repetition, frustration) | raises severity |
| loan ke liye call karte rehte hain | keep calling about loans | `notifications.*` or `credit.recovery-harassment` (read context) |
| bahut accha / badhiya / mast / zabardast | very good / great | praise |
| bekar / bakwas / faltu / ghatiya | useless / rubbish / worst | negative, look for the why |
| fraud hai / chor hai | it's a fraud / thief | `trust.*`, find the mechanism |
| dukaan / dukandaar / grahak | shop / shopkeeper / customer | merchant context |
| sahi se kaam nahi karta | doesn't work properly | look for which part |

## Patterns to watch

- **Misspelled English**: "scaner prablam" = scanner problem; "settelment", "paymant", "custmer cair". Read phonetically.
- **Mixed scripts in one review** — treat as one language.
- **Respect and politeness markers** ("sir please help", "ji") often come with severe problems; don't read politeness as low severity.
- **Amounts** ("₹2000 kat gaye") raise severity to 3. Don't quote exact amounts that could identify someone; "₹2,000" is fine, account numbers are not.
- **Star-text mismatch** is common: "5 star de raha hu par paisa wapas karo" (giving 5 stars but return my money) is a complaint.
- **Telecom names** (Jio, Airtel, Vi, BSNL) next to OTP problems are useful for root-cause; keep them.
- **Regional languages** (Tamil, Telugu, Kannada, Bengali, Marathi…): read and tag them like any other review; translate quotes to English in the report and keep the original in brackets.

## Quoting vernacular in the report

Show the translation first, original second, so readers who don't speak Hindi still get it:

> "Money got debited but the recharge didn't happen, third time this week" (_paisa kat gaya par recharge nahi hua, is hafte teesri baar_)

Report what share of reviews were vernacular. If it's high, it tells the team something about who their users are.
