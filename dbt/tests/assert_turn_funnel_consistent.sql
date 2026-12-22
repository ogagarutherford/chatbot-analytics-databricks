-- Turn 1 must include every conversation, and the funnel can only shrink from one turn to the next.
with f as (
    select turn_number, conversations_reaching_turn,
           lag(conversations_reaching_turn) over (order by turn_number) as previous_turn
    from {{ ref('mart_turn_dropoff') }}
)
select turn_number from f
where previous_turn is not null and conversations_reaching_turn > previous_turn
union all
select 1 from f
where turn_number = 1
  and conversations_reaching_turn <> (select count(*) from {{ ref('fct_conversations') }})
