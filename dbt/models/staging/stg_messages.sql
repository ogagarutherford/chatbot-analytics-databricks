select
    conversation_id,
    message_seq,
    concat(conversation_id, '-', cast(message_seq as string)) as message_id,
    sender,
    sent_at,
    text,
    text_clean,
    text_length,
    is_fallback_reply,
    is_agent_request,
    seconds_since_previous
from {{ source('silver', 'messages') }}
