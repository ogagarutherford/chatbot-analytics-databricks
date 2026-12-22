select
    customer_id,
    market,
    segment,
    signup_date
from {{ source('silver', 'customers') }}
