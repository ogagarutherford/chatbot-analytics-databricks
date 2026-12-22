-- A conversation can only be truly contained if the bot resolved it.
select conversation_id
from {{ ref('fct_conversations') }}
where is_truly_contained and not is_bot_resolved
