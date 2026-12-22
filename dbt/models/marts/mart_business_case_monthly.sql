-- Monthly value of the chatbot, the way finance would see it.
-- Saving per truly contained conversation = the average agent cost of an escalated conversation in that market and month
-- (what the contact would have cost if an agent had handled it) minus the bot's own cost.
-- "Reported" savings use the bot's own resolved flag; "true" savings use true containment.
with base as (
    select
        cast(date_trunc('month', conversation_date) as date) as month_start,
        market,
        count(*)                                         as conversations,
        sum(cast(bot_marked_resolved as int))            as reported_contained,
        sum(cast(is_truly_contained as int))             as truly_contained,
        sum(cast(is_escalated as int))                   as escalated,
        sum(agent_cost_eur)                              as agent_cost_eur,
        sum(bot_cost_eur)                                as bot_cost_eur
    from {{ ref('fct_conversations') }}
    group by all
),

priced as (
    select *,
        agent_cost_eur / nullif(escalated, 0)            as agent_cost_per_escalation_eur,
        bot_cost_eur / nullif(conversations, 0)          as bot_cost_per_conversation_eur
    from base
)

select
    month_start,
    market,
    conversations,
    reported_contained,
    truly_contained,
    escalated,
    round(agent_cost_eur, 2)                                                              as agent_cost_eur,
    round(bot_cost_eur, 2)                                                                as bot_cost_eur,
    round(agent_cost_eur + bot_cost_eur, 2)                                               as total_cost_eur,
    round(agent_cost_per_escalation_eur, 2)                                               as agent_cost_per_escalation_eur,
    round(reported_contained * (agent_cost_per_escalation_eur - bot_cost_per_conversation_eur), 2) as reported_savings_eur,
    round(truly_contained   * (agent_cost_per_escalation_eur - bot_cost_per_conversation_eur), 2) as true_savings_eur,
    round((reported_contained - truly_contained)
          * (agent_cost_per_escalation_eur - bot_cost_per_conversation_eur), 2)           as overstated_savings_eur
from priced
