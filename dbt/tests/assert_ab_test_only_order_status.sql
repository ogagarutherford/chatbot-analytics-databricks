-- Only conversations routed to order_status during the test window may carry a flow variant.
select conversation_id
from {{ ref('fct_conversations') }}
where flow_variant is not null
  and (predicted_intent <> 'order_status'
       or conversation_date not between date('{{ var("ab_test_start") }}') and date('{{ var("ab_test_end") }}'))
