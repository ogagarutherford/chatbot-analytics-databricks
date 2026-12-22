# NLU accuracy (Day 8)

Measured on the 3,000 conversations labelled by QA (synthetic data).

| Measure | Result |
|---|---|
| Overall intent accuracy | **84.0%** (95% CI ≈ 82.7–85.3%) |
| Best intents (F1) | human_request 0.98, account_login 0.96, order_status 0.93 |
| Weakest intents (recall) | product_question 0.71, delivery_issue 0.81, payment_issue 0.81 |

## What the confusion matrix shows
1. **Most errors fall into fallback**, not into a wrong intent: product questions (74), order status (56) and returns (41)
   are often simply not understood.
2. **Close-meaning pairs get swapped:** delivery_issue → order_status (42), refund_status → return_request (27),
   payment_issue → refund_status (20), cancel_order → return_request (18).
3. **A customer need the bot does not know exists:** QA labelled **75 conversations as `voucher_issue`**, an intent that
   is not in the bot's taxonomy. The bot sent 51 of them to fallback and 24 to payment_issue. Recall is 0%.
   This connects to the jump in fallback from mid-April (Day 7) and is investigated in Day 12.

## Calibration and a clarification threshold
Confidence is well calibrated: below 0.4 the bot is almost always wrong (0–1% accuracy); from 0.8 up it is right
97–99% of the time. Asking a clarifying question whenever confidence is below **0.5** would affect about 7% of
conversations, the ones where the bot is right only about 1 time in 10, while answers above 0.5 are ~90% accurate.

## Recommendations
- Add `voucher_issue` to the taxonomy with a self-service flow for promotion codes.
- Add training examples that separate delivery vs order status and refund vs return.
- Introduce a clarifying question below 0.5 confidence instead of a fallback loop.
