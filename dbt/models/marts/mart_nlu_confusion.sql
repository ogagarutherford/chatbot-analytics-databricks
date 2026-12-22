-- Confusion matrix of the bot's intent recognition on the human-labelled sample:
-- one row per (true intent, predicted intent) pair that occurs.
select
    human_intent                    as true_intent,
    predicted_intent,
    count(*)                        as conversations,
    human_intent = predicted_intent as is_correct
from {{ ref('fct_conversations') }}
where is_labelled
group by human_intent, predicted_intent
