-- Fails if the fact table lost or duplicated conversations compared with staging.
select abs((select count(*) from {{ ref('fct_conversations') }})
         - (select count(*) from {{ ref('stg_conversations') }})) as row_difference
having row_difference <> 0
