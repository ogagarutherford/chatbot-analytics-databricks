-- One row per conversation. Thin layer over silver: consistent names and only the columns marts need.
select
    conversation_id,
    customer_id,
    order_id,
    market,
    language,
    channel,
    bot_version,
    flow_variant,

    started_at,
    ended_at,
    conversation_date,
    week_start,
    hour_of_day,
    duration_seconds,

    predicted_intent,
    nlu_confidence,
    is_fallback,

    outcome,
    is_bot_resolved,
    is_escalated,
    is_abandoned,
    bot_marked_resolved,
    is_falsely_marked_resolved,
    is_truly_contained,
    escalation_reason,

    has_recontact_7d,
    is_repeat_contact_7d,
    next_conversation_id,

    csat_score,
    csat_responded,
    csat_positive,

    agent_id,
    agent_team,
    agent_handle_time_sec,
    agent_cost_eur,
    bot_cost_eur,

    n_messages,
    n_customer_messages,
    n_bot_messages,
    n_fallback_replies,
    had_fallback_loop,
    customer_asked_for_agent,
    avg_bot_reply_seconds,
    first_customer_message
from {{ source('silver', 'conversations') }}
