-- Parla · Day 14 · Datasets for the Databricks AI/BI dashboard
-- In the dashboard editor, open the Data tab and add each query below as its own dataset, with the name in brackets.

-- [headline]  one row of headline KPIs
SELECT
  SUM(conversations)                                          AS conversations,
  ROUND(SUM(reported_contained) / SUM(conversations), 3)      AS reported_containment,
  ROUND(SUM(truly_contained)    / SUM(conversations), 3)      AS true_containment,
  ROUND(SUM(escalated)          / SUM(conversations), 3)      AS escalation_rate,
  ROUND(SUM(csat_score_sum)     / SUM(csat_responses), 2)     AS avg_csat,
  ROUND(SUM(total_cost_eur)     / SUM(conversations), 2)      AS cost_per_conversation_eur
FROM workspace.parla_gold.mart_kpis_daily;

-- [weekly_trend]  reported vs true containment and fallback, all markets
SELECT week_start, reported_containment, true_containment, fallback_rate, escalation_rate, avg_csat
FROM workspace.parla_gold.mart_kpis_weekly
WHERE market = 'ALL';

-- [by_intent]  performance by predicted intent
SELECT i.intent_name, i.intent_group,
       SUM(k.conversations)                                     AS conversations,
       ROUND(SUM(k.reported_contained) / SUM(k.conversations), 3) AS reported_containment,
       ROUND(SUM(k.truly_contained)    / SUM(k.conversations), 3) AS true_containment,
       ROUND(SUM(k.csat_score_sum)     / SUM(k.csat_responses), 2) AS avg_csat
FROM workspace.parla_gold.mart_kpis_daily k
JOIN workspace.parla_gold.dim_intent i ON k.predicted_intent = i.intent
GROUP BY ALL;

-- [fallback_by_market]  7-day fallback share per market (shows the April jump and the French bug)
SELECT conversation_date, market, recent_7d_share AS fallback_share_7d, is_alert
FROM workspace.parla_gold.mart_intent_monitor
WHERE predicted_intent = 'fallback';

-- [nlu_quality]  precision and recall per intent
SELECT intent, in_bot_taxonomy, actual_count, precision, recall, f1, recall_ci_low, recall_ci_high
FROM workspace.parla_gold.mart_nlu_intent_metrics
WHERE intent <> 'fallback';

-- [alerts]  incidents raised by the daily monitor
SELECT market, predicted_intent, direction,
       MIN(conversation_date) AS first_alert, MAX(conversation_date) AS last_alert,
       COUNT(*) AS alert_days, MAX(ABS(z_score)) AS max_abs_z
FROM workspace.parla_gold.mart_intent_monitor
WHERE is_alert
GROUP BY ALL;

-- [release_impact]  difference-in-differences for market-specific releases
SELECT bot_version, release_date, predicted_intent, did_estimate, did_ci_low, did_ci_high, z_score, is_significant_shift
FROM workspace.parla_gold.mart_release_impact;

-- [value_monthly]  true vs reported savings
SELECT month_start,
       ROUND(SUM(total_cost_eur), 0)          AS total_cost_eur,
       ROUND(SUM(reported_savings_eur), 0)    AS reported_savings_eur,
       ROUND(SUM(true_savings_eur), 0)        AS true_savings_eur,
       ROUND(SUM(overstated_savings_eur), 0)  AS overstated_savings_eur
FROM workspace.parla_gold.mart_business_case_monthly
GROUP BY month_start;
