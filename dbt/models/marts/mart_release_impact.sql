-- Release guardrail: did a market-specific release change how often each intent is recognised?
-- Difference-in-differences: change in the release market(s) minus change in the other markets
-- over the same 14 days before and after the release. Releases to ALL markets have no control group and are skipped.
{% set window_days = 14 %}

with releases as (
    select bot_version, release_date, markets
    from {{ ref('stg_bot_releases') }}
    where not array_contains(markets, 'ALL')
),

daily as (
    select conversation_date, market, predicted_intent, sum(conversations) as conversations
    from {{ ref('mart_kpis_daily') }}
    group by all
),

periods as (
    select
        r.bot_version,
        r.release_date,
        d.predicted_intent,
        array_contains(r.markets, d.market)                                   as is_release_market,
        case when d.conversation_date <  r.release_date then 'pre' else 'post' end as period,
        d.conversations
    from releases r
    join daily d
      on d.conversation_date >= date_sub(r.release_date, {{ window_days }})
     and d.conversation_date <  date_add(r.release_date, {{ window_days }})
),

intent_counts as (
    select bot_version, release_date, is_release_market, period, predicted_intent, sum(conversations) as conversations
    from periods
    group by all
),

totals as (
    select bot_version, is_release_market, period, sum(conversations) as total
    from intent_counts
    group by all
),

shares as (
    select i.bot_version, i.release_date, i.predicted_intent, i.is_release_market, i.period,
           i.conversations / nullif(t.total, 0) as share, t.total
    from intent_counts i
    join totals t using (bot_version, is_release_market, period)
),

wide as (
    select
        bot_version,
        release_date,
        predicted_intent,
        max(case when is_release_market     and period = 'pre'  then share end) as treated_pre,
        max(case when is_release_market     and period = 'post' then share end) as treated_post,
        max(case when not is_release_market and period = 'pre'  then share end) as control_pre,
        max(case when not is_release_market and period = 'post' then share end) as control_post,
        max(case when is_release_market     and period = 'pre'  then total end) as n_treated_pre,
        max(case when is_release_market     and period = 'post' then total end) as n_treated_post,
        max(case when not is_release_market and period = 'pre'  then total end) as n_control_pre,
        max(case when not is_release_market and period = 'post' then total end) as n_control_post
    from shares
    group by all
),

did as (
    select *,
        (treated_post - treated_pre) - (control_post - control_pre) as did_estimate,
        sqrt(  treated_pre  * (1 - treated_pre)  / n_treated_pre
             + treated_post * (1 - treated_post) / n_treated_post
             + control_pre  * (1 - control_pre)  / n_control_pre
             + control_post * (1 - control_post) / n_control_post)  as did_std_error
    from wide
    where treated_pre is not null and treated_post is not null
      and control_pre is not null and control_post is not null
)

select
    bot_version,
    release_date,
    predicted_intent,
    round(treated_pre, 4)                                  as release_market_share_before,
    round(treated_post, 4)                                 as release_market_share_after,
    round(control_pre, 4)                                  as other_markets_share_before,
    round(control_post, 4)                                 as other_markets_share_after,
    round(did_estimate, 4)                                 as did_estimate,
    round(did_estimate - 1.96 * did_std_error, 4)          as did_ci_low,
    round(did_estimate + 1.96 * did_std_error, 4)          as did_ci_high,
    round(did_estimate / nullif(did_std_error, 0), 2)                 as z_score,
    coalesce(abs(did_estimate / nullif(did_std_error, 0)) >= 3, false)                 as is_significant_shift
from did
