# Emerging intents (Day 12)

Notebook: `databricks/notebooks/08_emerging_intents.py`. Synthetic data.

## Method
1. Take the first customer message of every fallback conversation, lower-case it and replace order numbers with `<order_id>`.
2. Keep phrases with at least 20 conversations and flag them as **emerging** if first seen more than 4 weeks after the data starts.
3. Check every phrase against the bot's taxonomy with **`ai_classify`** (labels = known intents + "none of these"),
   then ask **`ai_query`** to name the theme behind the "none of these" phrases.
4. Recompute the weekly fallback rate with and without the emerging phrases.

## Findings
**Five phrases appear from nowhere on 13 April 2026**, all about one problem:

| Phrase | Fallback conversations |
|---|---|
| my code spring20 doesn't work | ~375 |
| voucher not accepted at checkout | ~374 |
| spring20 gives an error | 369 |
| promo code not applied to my basket | 367 |
| discount code says invalid | 359 |

This is a **voucher / promo-code problem** that started with the SPRING20 spring promotion. The bot has no intent for it.

**It explains the fallback jump.** Weekly fallback rose from ~9.5% to ~12.5–13.7% from 13 April. Without these
phrases it stays at its usual 8–10%. The remaining bump in late May is the French release bug (Day 9).

**The bot handles these customers badly:** about 2,950 conversations in total. 1,844 hit fallback and 1,085 were
wrongly routed to payment_issue. True containment is about 5% and CSAT 2.3–2.6, the lowest of any group.

## Recommendations
1. Add a `voucher_issue` intent with a self-service flow: check the code, explain the conditions, apply it or hand over.
2. Make promotions part of the bot release checklist: every new campaign code gets an FAQ answer before launch.
3. Run this emerging-phrase check weekly alongside the Day 9 monitor, so new needs are named within days.
