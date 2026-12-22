-- Precision, recall and F1 per intent on the human-labelled sample, with a 95% Wilson interval on recall.
-- precision = of the conversations the bot labelled X, how many really were X
-- recall    = of the conversations that really were X, how many the bot labelled X
with labelled as (
    select human_intent, predicted_intent
    from {{ ref('fct_conversations') }}
    where is_labelled
),

intents as (
    select human_intent as intent from labelled
    union
    select predicted_intent from labelled
),

counts as (
    select
        i.intent,
        sum(case when l.human_intent = i.intent then 1 else 0 end)                                   as actual_count,
        sum(case when l.predicted_intent = i.intent then 1 else 0 end)                               as predicted_count,
        sum(case when l.human_intent = i.intent and l.predicted_intent = i.intent then 1 else 0 end) as true_positives
    from intents i
    cross join labelled l
    group by i.intent
),

metrics as (
    select
        intent,
        actual_count,
        predicted_count,
        true_positives,
        true_positives / nullif(predicted_count, 0) as precision_raw,
        true_positives / nullif(actual_count, 0)    as recall_raw
    from counts
)

select
    m.intent,
    coalesce(t.in_bot_taxonomy, false)                                          as in_bot_taxonomy,
    m.actual_count,
    m.predicted_count,
    m.true_positives,
    round(m.precision_raw, 3)                                                   as precision,
    round(m.recall_raw, 3)                                                      as recall,
    round(2 * m.precision_raw * m.recall_raw / nullif(m.precision_raw + m.recall_raw, 0), 3) as f1,
    -- 95% Wilson score interval for recall (z = 1.96): honest uncertainty for small samples
    round(
        (m.recall_raw + 1.9208 / nullif(m.actual_count, 0)
         - 1.96 * sqrt(m.recall_raw * (1 - m.recall_raw) / nullif(m.actual_count, 0) + 0.9604 / nullif(power(m.actual_count, 2), 0)))
        / (1 + 3.8416 / nullif(m.actual_count, 0)), 3)                                     as recall_ci_low,
    round(
        (m.recall_raw + 1.9208 / nullif(m.actual_count, 0)
         + 1.96 * sqrt(m.recall_raw * (1 - m.recall_raw) / nullif(m.actual_count, 0) + 0.9604 / nullif(power(m.actual_count, 2), 0)))
        / (1 + 3.8416 / nullif(m.actual_count, 0)), 3)                                     as recall_ci_high
from metrics m
left join {{ ref('dim_intent') }} t on m.intent = t.intent
