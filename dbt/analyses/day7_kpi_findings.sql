-- Parla · Day 7 · KPI findings. Run each query in the Databricks SQL Editor.

-- 1. Headline: reported vs true containment over the whole period, by market
SELECT market,
       SUM(conversations)                                              AS conversations,
       ROUND(SUM(reported_contained) / SUM(conversations), 3)          AS reported_containment,
       ROUND(SUM(truly_contained)    / SUM(conversations), 3)          AS true_containment,
       ROUND(SUM(escalated)          / SUM(conversations), 3)          AS escalation_rate,
       ROUND(SUM(csat_score_sum)     / SUM(csat_responses), 2)         AS avg_csat
FROM workspace.parla_gold.mart_kpis_daily
GROUP BY ROLLUP(market)
ORDER BY market NULLS LAST;

-- 2. Weekly trend for all markets: where does true containment dip?
SELECT week_start, reported_containment, true_containment, containment_overstatement, fallback_rate, escalation_rate
FROM workspace.parla_gold.mart_kpis_weekly
WHERE market = 'ALL'
ORDER BY week_start;

-- 3. France vs the rest, weekly fallback rate (look at mid-May to end of May)
SELECT week_start, market, fallback_rate, escalation_rate, true_containment
FROM workspace.parla_gold.mart_kpis_weekly
WHERE market IN ('FR', 'DE')
ORDER BY week_start, market;

-- 4. Which predicted intents does the bot really handle?
SELECT predicted_intent,
       SUM(conversations)                                     AS conversations,
       ROUND(SUM(reported_contained) / SUM(conversations), 3) AS reported_containment,
       ROUND(SUM(truly_contained)    / SUM(conversations), 3) AS true_containment,
       ROUND(SUM(csat_score_sum)     / SUM(csat_responses), 2) AS avg_csat
FROM workspace.parla_gold.mart_kpis_daily
GROUP BY predicted_intent
ORDER BY conversations DESC;

-- 5. Channel comparison
SELECT channel,
       SUM(conversations)                                     AS conversations,
       ROUND(SUM(truly_contained) / SUM(conversations), 3)    AS true_containment,
       ROUND(SUM(total_cost_eur)  / SUM(conversations), 2)    AS cost_per_conversation_eur
FROM workspace.parla_gold.mart_kpis_daily
GROUP BY channel
ORDER BY conversations DESC;
