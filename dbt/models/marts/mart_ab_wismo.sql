-- A/B test of the order-status ("where is my order?") flow, 2–29 March 2026.
-- Conversations the bot routed to order_status were randomly assigned to wismo_v1 (control) or wismo_v2 (new flow).
-- One row per variant with counts, so the notebook can compute rates, intervals and significance.
select
    flow_variant,
    count(*)                                                       as conversations,
    count(distinct customer_id)                                    as customers,
    sum(cast(is_truly_contained as int))                           as truly_contained,
    sum(cast(is_bot_resolved as int))                              as bot_resolved,
    sum(cast(is_escalated as int))                                 as escalated,
    sum(cast(is_abandoned as int))                                 as abandoned,
    sum(cast(has_recontact_7d as int))                             as recontacted_7d,
    sum(cast(csat_responded as int))                               as csat_responses,
    sum(coalesce(csat_score, 0))                                   as csat_score_sum,
    sum(coalesce(cast(csat_score as double), 0) * coalesce(csat_score, 0)) as csat_score_sq_sum,
    round(avg(n_bot_messages), 2)                                  as avg_bot_messages,
    round(avg(duration_seconds), 1)                                as avg_duration_seconds,
    round(sum(total_cost_eur), 2)                                  as total_cost_eur
from {{ ref('fct_conversations') }}
where flow_variant is not null
  and conversation_date between date('{{ var("ab_test_start") }}') and date('{{ var("ab_test_end") }}')
group by flow_variant
