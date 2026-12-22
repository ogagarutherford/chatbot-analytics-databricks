select
    agent_id,
    market,
    team,
    cost_per_hour_eur
from {{ source('silver', 'agents') }}
