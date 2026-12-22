-- Same test split by market and channel, to check the effect is consistent (not driven by one segment).
select
    flow_variant,
    market,
    channel,
    count(*)                                  as conversations,
    sum(cast(is_truly_contained as int))      as truly_contained,
    sum(cast(is_bot_resolved as int))         as bot_resolved
from {{ ref('fct_conversations') }}
where flow_variant is not null
  and conversation_date between date('{{ var("ab_test_start") }}') and date('{{ var("ab_test_end") }}')
group by all
