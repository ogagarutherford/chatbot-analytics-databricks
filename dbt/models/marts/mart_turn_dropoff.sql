-- Conversation length funnel: how many conversations reach each bot turn, and how they end when they stop there.
with conv as (
    select conversation_id, n_bot_messages, outcome, predicted_intent = 'fallback' as is_fallback
    from {{ ref('fct_conversations') }}
),

turns as (
    select c.*, t.turn_number
    from conv c
    lateral view explode(sequence(1, c.n_bot_messages)) t as turn_number
)

select
    turn_number,
    count(*)                                                                         as conversations_reaching_turn,
    sum(case when turn_number = n_bot_messages then 1 else 0 end)                    as conversations_ending_here,
    sum(case when turn_number = n_bot_messages and outcome = 'bot_resolved' then 1 else 0 end) as ended_resolved,
    sum(case when turn_number = n_bot_messages and outcome = 'escalated' then 1 else 0 end)    as ended_escalated,
    sum(case when turn_number = n_bot_messages and outcome = 'abandoned' then 1 else 0 end)    as ended_abandoned,
    sum(cast(is_fallback as int))                                                    as fallback_conversations_reaching_turn
from turns
group by turn_number
