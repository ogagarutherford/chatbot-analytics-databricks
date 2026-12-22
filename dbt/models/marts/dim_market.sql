select
    market,
    country_name,
    language,
    region
from {{ ref('markets') }}
