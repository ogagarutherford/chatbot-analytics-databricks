-- How the number of "Sorry, I didn't get that" replies relates to outcomes and satisfaction.
select
    case when n_fallback_replies = 0 then '0'
         when n_fallback_replies <= 3 then '1-3'
         else '4+' end                                           as fallback_replies,
    count(*)                                                     as conversations,
    round(avg(cast(is_truly_contained as int)), 4)               as true_containment,
    round(avg(cast(is_escalated as int)), 4)                     as escalation_rate,
    round(avg(cast(is_abandoned as int)), 4)                     as abandonment_rate,
    round(avg(cast(customer_asked_for_agent as int)), 4)         as asked_for_agent_rate,
    round(avg(cast(has_recontact_7d as int)), 4)                 as recontact_rate_7d,
    round(avg(csat_score), 2)                                    as avg_csat,
    sum(cast(csat_responded as int))                             as csat_responses,
    round(avg(duration_seconds), 0)                              as avg_duration_seconds
from {{ ref('fct_conversations') }}
group by 1
