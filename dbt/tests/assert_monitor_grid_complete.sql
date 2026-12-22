-- The monitor needs one row per day, market and intent; a gap would break the rolling windows.
select count(*) as rows_found
from {{ ref('mart_intent_monitor') }}
having count(*) <> (select count(*) from {{ ref('dim_date') }})
                  * (select count(*) from {{ ref('dim_market') }})
                  * (select count(*) from {{ ref('dim_intent') }})
