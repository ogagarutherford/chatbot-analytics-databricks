-- True savings can never exceed the savings the bot reports for itself.
select month_start, market
from {{ ref('mart_business_case_monthly') }}
where true_savings_eur > reported_savings_eur + 0.01
