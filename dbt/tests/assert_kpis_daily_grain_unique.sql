-- One row per date, market, channel and predicted intent.
select conversation_date, market, channel, predicted_intent, count(*) as n
from {{ ref('mart_kpis_daily') }}
group by all
having count(*) > 1
