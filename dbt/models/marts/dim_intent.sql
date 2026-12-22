select
    intent,
    intent_name,
    intent_group,
    in_bot_taxonomy,
    designed_for_self_service
from {{ ref('intent_taxonomy') }}
