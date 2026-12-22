# Conversation friction (Day 11)

Synthetic data, 117,019 conversations.

## 1. Conversations that run long are lost
About half of the conversations that end at bot turns 2–5 are resolved (51–58%). Of those that reach turn 6 or 7,
only **~5%** end resolved; the rest are escalated or abandoned. If the bot has not solved it by turn 5, it will not.

## 2. Fallback loops are the biggest source of friction

| "Didn't get that" replies | Conversations | True containment | Abandoned | Asked for agent | CSAT | Duration |
|---|---|---|---|---|---|---|
| 0 | 104,240 | 41.4% | 14.0% | 4.8% | 3.64 | 4.6 min |
| 1–3 | 2,674 | 8.8% | 30.1% | 28.4% | 2.71 | 6.3 min |
| 4+ | 10,105 | 5.4% | 31.0% | 52.4% | 2.66 | 7.6 min |

About **11%** of conversations get stuck in a loop (3+ fallback replies). The bot almost never recovers them, a third of
those customers leave with no answer (~3,900 people), half ask for a human, and CSAT drops by a full point. Together
they spend roughly **590 extra hours** in the chat compared with a normal conversation.

## 3. Not all handoffs are equal

| Escalation reason | Conversations | CSAT | Handle time |
|---|---|---|---|
| Customer requested agent | 12,027 | 3.67 | 6.3 min |
| Policy requires agent | 11,884 | 3.66 | 6.4 min |
| Repeat contact | 8,821 | **2.98** | **7.3 min** |
| Fallback loop | 6,236 | **2.82** | 6.3 min |
| Low confidence | 4,785 | 3.65 | 6.4 min |

Planned handoffs (policy, low confidence, customer request) keep CSAT around 3.7. Handoffs that come **after a failure**
(a loop or a repeat contact) score a full point lower, and repeat contacts take agents the longest.

## 4. Where customers give up
Abandonment is highest for **payment issues (24.7%)**, **delivery issues (21.0%)** and product questions (18.4%), against
9.1% for order status. Channel makes no difference (app, web and WhatsApp all 16%).

## Recommendations
1. **Hand over after the second fallback reply** (or offer a menu of the top intents) instead of repeating "Sorry, I
   didn't get that". This targets the 11% of conversations with the worst outcomes.
2. **Escalate by turn 5** when the bot has not resolved the question: later turns almost never succeed.
3. **Prioritise payment and delivery flows** for redesign, given their abandonment rates.
