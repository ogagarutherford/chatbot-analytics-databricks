-- Early-warning monitor: for every day, market and predicted intent, compare the intent's share of conversations
-- in the last 7 days with its share in the 28 days before that. A large, statistically clear shift raises an alert.
-- (Binomial z-score: how many standard errors the recent share sits away from the baseline share.)
{% set recent_days = 7 %}
{% set baseline_days = 28 %}
{% set z_threshold = 4 %}
{% set min_share_change = 0.02 %}

with daily as (
    select conversation_date, market, predicted_intent, sum(conversations) as conversations
    from {{ ref('mart_kpis_daily') }}
    group by all
),

-- complete grid so days with zero conversations for an intent still count as zero
grid as (
    select d.date_day as conversation_date, m.market, i.intent as predicted_intent
    from {{ ref('dim_date') }} d
    cross join {{ ref('dim_market') }} m
    cross join {{ ref('dim_intent') }} i
),

filled as (
    select g.*,
           coalesce(x.conversations, 0) as conversations
    from grid g
    left join daily x
      on  g.conversation_date = x.conversation_date
      and g.market = x.market
      and g.predicted_intent = x.predicted_intent
),

with_totals as (
    select *,
           sum(conversations) over (partition by market, conversation_date) as market_conversations
    from filled
),

windows as (
    select *,
        sum(conversations)        over w_recent   as recent_intent,
        sum(market_conversations) over w_recent   as recent_total,
        sum(conversations)        over w_baseline as baseline_intent,
        sum(market_conversations) over w_baseline as baseline_total,
        count(*)                  over w_baseline as baseline_days_available
    from with_totals
    window
        w_recent   as (partition by market, predicted_intent order by conversation_date
                       rows between {{ recent_days - 1 }} preceding and current row),
        w_baseline as (partition by market, predicted_intent order by conversation_date
                       rows between {{ recent_days + baseline_days - 1 }} preceding and {{ recent_days }} preceding)
),

scored as (
    select
        conversation_date,
        market,
        predicted_intent,
        conversations,
        market_conversations,
        recent_intent / nullif(recent_total, 0)                                 as recent_share,
        baseline_intent / nullif(baseline_total, 0)                             as baseline_share,
        recent_total,
        baseline_days_available
    from windows
)

select
    conversation_date,
    market,
    predicted_intent,
    conversations,
    market_conversations,
    round(recent_share, 4)                                                       as recent_7d_share,
    round(baseline_share, 4)                                                     as baseline_28d_share,
    round(recent_share - baseline_share, 4)                                      as share_change,
    round((recent_share - baseline_share)
          / nullif(sqrt(baseline_share * (1 - baseline_share) / nullif(recent_total, 0)), 0), 2)       as z_score,
    baseline_days_available = {{ baseline_days }}
      and baseline_share > 0
      and abs(recent_share - baseline_share) >= {{ min_share_change }}
      and abs((recent_share - baseline_share)
              / nullif(sqrt(baseline_share * (1 - baseline_share) / nullif(recent_total, 0)), 0)) >= {{ z_threshold }}
                                                                                 as is_alert,
    case when recent_share > baseline_share then 'up' else 'down' end            as direction
from scored
