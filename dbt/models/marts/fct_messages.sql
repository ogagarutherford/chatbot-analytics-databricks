-- One row per message, with the conversation context needed for friction and text analysis.
select
    m.message_id,
    m.conversation_id,
    m.message_seq,
    cast(ceil(m.message_seq / 2.0) as int)                     as turn_number,
    m.sender,
    m.sent_at,
    m.text,
    m.text_clean,
    m.text_length,
    m.is_fallback_reply,
    m.is_agent_request,
    m.seconds_since_previous,
    m.sender = 'customer' and m.message_seq = 1                as is_first_customer_message,

    c.market,
    c.channel,
    c.bot_version,
    c.conversation_date,
    c.predicted_intent,
    c.outcome
from {{ ref('stg_messages') }} m
join {{ ref('stg_conversations') }} c on m.conversation_id = c.conversation_id
