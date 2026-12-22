-- The human-labelled sample must stay at 3,000 conversations.
select count(*) as labelled
from {{ ref('fct_conversations') }}
where is_labelled
having count(*) <> 3000
