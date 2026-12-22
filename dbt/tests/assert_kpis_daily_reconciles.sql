-- The daily KPI table must add back to the fact table: same conversations, same truly contained, same cost.
with k as (
    select sum(conversations) as conversations, sum(truly_contained) as truly_contained, round(sum(total_cost_eur), 0) as cost
    from {{ ref('mart_kpis_daily') }}
),
f as (
    select count(*) as conversations, sum(cast(is_truly_contained as int)) as truly_contained, round(sum(total_cost_eur), 0) as cost
    from {{ ref('fct_conversations') }}
)
select * from k, f
where k.conversations <> f.conversations
   or k.truly_contained <> f.truly_contained
   or abs(k.cost - f.cost) > 1
