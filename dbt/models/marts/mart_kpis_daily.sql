-- Daily KPI building blocks by market, channel and predicted intent.
-- Stores COUNTS and SUMS only (never rates), so any dashboard can aggregate up to week, month or total
-- and then divide, without averaging averages.
{% set flags = [
    ('bot_marked_resolved',        'reported_contained'),
    ('is_bot_resolved',            'bot_resolved'),
    ('is_truly_contained',         'truly_contained'),
    ('is_falsely_marked_resolved', 'falsely_marked_resolved'),
    ('is_escalated',               'escalated'),
    ('is_abandoned',               'abandoned'),
    ('is_fallback',                'fallback'),
    ('has_recontact_7d',           'recontacted_7d'),
    ('is_repeat_contact_7d',       'repeat_contacts_7d'),
    ('had_fallback_loop',          'fallback_loops'),
    ('customer_asked_for_agent',   'asked_for_agent'),
    ('csat_responded',             'csat_responses'),
    ('csat_positive',              'csat_positive'),
] %}

select
    conversation_date,
    market,
    channel,
    predicted_intent,
    count(*)                                         as conversations,
    {% for col, alias in flags -%}
    sum(cast(coalesce({{ col }}, false) as int))     as {{ alias }},
    {% endfor -%}
    sum(coalesce(csat_score, 0))                     as csat_score_sum,
    sum(coalesce(agent_handle_time_sec, 0))          as agent_handle_time_sec,
    round(sum(agent_cost_eur), 2)                    as agent_cost_eur,
    round(sum(bot_cost_eur), 2)                      as bot_cost_eur,
    round(sum(total_cost_eur), 2)                    as total_cost_eur
from {{ ref('fct_conversations') }}
group by conversation_date, market, channel, predicted_intent
