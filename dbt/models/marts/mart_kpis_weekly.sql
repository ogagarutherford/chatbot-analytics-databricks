-- Weekly KPI scorecard by market (plus an 'ALL' total), with the rates leadership reads.
with daily as (
    select d.week_start, k.*
    from {{ ref('mart_kpis_daily') }} k
    join {{ ref('dim_date') }} d on k.conversation_date = d.date_day
),

by_market as (
    select
        week_start,
        market,
        sum(conversations)            as conversations,
        sum(reported_contained)       as reported_contained,
        sum(bot_resolved)             as bot_resolved,
        sum(truly_contained)          as truly_contained,
        sum(escalated)                as escalated,
        sum(abandoned)                as abandoned,
        sum(fallback)                 as fallback,
        sum(recontacted_7d)           as recontacted_7d,
        sum(csat_responses)           as csat_responses,
        sum(csat_positive)            as csat_positive,
        sum(csat_score_sum)           as csat_score_sum,
        sum(agent_handle_time_sec)    as agent_handle_time_sec,
        sum(total_cost_eur)           as total_cost_eur
    from daily
    group by week_start, market
),

with_total as (
    select * from by_market
    union all
    select week_start, 'ALL' as market,
           sum(conversations), sum(reported_contained), sum(bot_resolved), sum(truly_contained),
           sum(escalated), sum(abandoned), sum(fallback), sum(recontacted_7d),
           sum(csat_responses), sum(csat_positive), sum(csat_score_sum),
           sum(agent_handle_time_sec), sum(total_cost_eur)
    from by_market
    group by week_start
)

select
    week_start,
    market,
    conversations,
    round(reported_contained / conversations, 4)                    as reported_containment,
    round(bot_resolved / conversations, 4)                          as bot_resolved_rate,
    round(truly_contained / conversations, 4)                       as true_containment,
    round((reported_contained - truly_contained) / conversations, 4) as containment_overstatement,
    round(escalated / conversations, 4)                             as escalation_rate,
    round(abandoned / conversations, 4)                             as abandonment_rate,
    round(fallback / conversations, 4)                              as fallback_rate,
    round(recontacted_7d / conversations, 4)                        as recontact_rate_7d,
    round(csat_responses / conversations, 4)                        as csat_response_rate,
    round(csat_score_sum / nullif(csat_responses, 0), 2)            as avg_csat,
    round(csat_positive / nullif(csat_responses, 0), 4)             as csat_positive_share,
    round(agent_handle_time_sec / nullif(escalated, 0) / 60, 1)     as avg_handle_time_min,
    round(total_cost_eur / conversations, 2)                        as cost_per_conversation_eur,
    round(total_cost_eur, 2)                                        as total_cost_eur
from with_total
