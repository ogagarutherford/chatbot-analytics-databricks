-- One row per conversation: the central fact table for all chatbot KPIs.
with conversations as (
    select * from {{ ref('stg_conversations') }}
),

labels as (
    select conversation_id, human_intent from {{ ref('stg_intent_labels') }}
),

releases as (
    select bot_version, release_date from {{ ref('stg_bot_releases') }}
)

select
    c.conversation_id,
    c.customer_id,
    c.order_id,
    c.market,
    c.channel,
    c.bot_version,
    r.release_date                                             as bot_release_date,
    c.flow_variant,

    c.started_at,
    c.ended_at,
    c.conversation_date,
    c.week_start,
    c.hour_of_day,
    c.duration_seconds,

    c.predicted_intent,
    c.nlu_confidence,
    c.is_fallback,

    -- ground truth for the labelled sample (null for unlabelled conversations)
    l.human_intent,
    l.conversation_id is not null                              as is_labelled,
    case when l.conversation_id is not null
         then c.predicted_intent = l.human_intent end          as is_intent_correct,

    c.outcome,
    c.is_bot_resolved,
    c.is_escalated,
    c.is_abandoned,
    c.bot_marked_resolved,
    c.is_falsely_marked_resolved,
    c.is_truly_contained,
    c.escalation_reason,
    c.has_recontact_7d,
    c.is_repeat_contact_7d,

    c.csat_score,
    c.csat_responded,
    c.csat_positive,

    c.agent_id,
    c.agent_team,
    c.agent_handle_time_sec,
    c.agent_cost_eur,
    c.bot_cost_eur,
    c.agent_cost_eur + c.bot_cost_eur                          as total_cost_eur,

    c.n_messages,
    c.n_customer_messages,
    c.n_bot_messages,
    c.n_fallback_replies,
    c.had_fallback_loop,
    c.customer_asked_for_agent,
    c.avg_bot_reply_seconds,
    c.first_customer_message
from conversations c
left join labels l   on c.conversation_id = l.conversation_id
left join releases r on c.bot_version = r.bot_version
