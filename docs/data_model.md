# Data model (Day 6)

A star schema in `workspace.parla_gold`, built by dbt on top of the staging views.

```
                 dim_date (date_day)
                       │
dim_market ── fct_conversations ── dim_intent
 (market)      (conversation_id)    (intent)
                       │
                 fct_messages (message_id)
```

| Model | Grain | Rows | Notes |
|---|---|---|---|
| `fct_conversations` | one conversation | 117,019 | Outcomes, true containment, repeat contacts, CSAT, cost, NLU label match |
| `fct_messages` | one message | 903,346 | Turn number, fallback and agent-request flags, conversation context |
| `dim_date` | one day | 175 | Week, month, weekend and A/B-test-window flags |
| `dim_intent` | one intent | 11 | From the `intent_taxonomy` seed: names, groups, self-service design |
| `dim_market` | one market | 4 | From the `markets` seed |

## Key fields added in the marts
- `is_labelled`, `human_intent`, `is_intent_correct`: ground truth for the 3,000-conversation QA sample (overall NLU accuracy ≈ 84%).
- `bot_release_date`: when the bot version handling the conversation was released.
- `total_cost_eur`: agent cost + €0.40 bot cost.
- `turn_number`: message pairs (customer message + bot reply) in order.

## Tests
58 in total: 31 on staging, 21 on marts and seeds (keys, relationships to every dimension, not-null release dates and costs)
and 3 singular tests: the fact table keeps every conversation, true containment never exceeds bot resolution,
and the labelled sample stays at exactly 3,000.
