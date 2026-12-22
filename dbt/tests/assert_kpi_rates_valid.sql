-- Rates must sit between 0 and 1, and true containment can never exceed reported containment.
select week_start, market
from {{ ref('mart_kpis_weekly') }}
where true_containment < 0 or true_containment > 1
   or reported_containment < 0 or reported_containment > 1
   or true_containment > reported_containment
