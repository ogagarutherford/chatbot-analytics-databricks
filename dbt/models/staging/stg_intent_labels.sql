select
    conversation_id,
    human_intent,
    labelled_by,
    labelled_at
from {{ source('silver', 'intent_labels') }}
