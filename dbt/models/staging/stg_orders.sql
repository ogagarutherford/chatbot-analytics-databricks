select
    order_id,
    customer_id,
    order_ts,
    order_date,
    order_value_eur,
    status as order_status
from {{ source('silver', 'orders') }}
