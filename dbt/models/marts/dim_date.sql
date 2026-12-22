-- One row per calendar day covered by the data, with business-calendar flags.
with bounds as (
    select min(conversation_date) as first_day, max(conversation_date) as last_day
    from {{ ref('stg_conversations') }}
),

days as (
    select explode(sequence(first_day, last_day, interval 1 day)) as date_day
    from bounds
)

select
    date_day,
    cast(date_trunc('week', date_day) as date)                     as week_start,
    cast(date_trunc('month', date_day) as date)                    as month_start,
    year(date_day)                                                  as year,
    month(date_day)                                                 as month,
    weekofyear(date_day)                                            as iso_week,
    date_format(date_day, 'EEEE')                                   as day_name,
    dayofweek(date_day) in (1, 7)                                   as is_weekend,
    date_day between date('{{ var("ab_test_start") }}') and date('{{ var("ab_test_end") }}') as is_ab_test_window
from days
