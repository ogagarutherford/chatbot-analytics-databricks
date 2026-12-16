# 15-day plan

| Day | Focus | Output |
|---|---|---|
| 1 | Concept, synthetic data generator, KPI dictionary | `generate_data.py`, docs |
| 2 | Databricks Free Edition setup, catalog/schema, upload to a Volume | Raw files in Unity Catalog |
| 3 | Bronze Delta tables with PySpark | `bronze.*` tables |
| 4 | Silver layer: cleaning, types, conversation metrics from messages | `silver.*` tables |
| 5 | dbt-databricks setup and staging models | dbt project connected to a SQL warehouse |
| 6 | Core marts: fct_conversations, fct_messages, dim_intent, dim_date | Tested marts |
| 7 | KPI layer: reported vs true containment, escalation, repeat contacts, CSAT | `mart_kpis_daily` |
| 8 | NLU accuracy: confusion matrix, precision and recall per intent | Analysis notebook |
| 9 | Monitoring: intent trend and anomaly detection, release impact | Alert logic |
| 10 | A/B test of the order-status flow | Test read-out |
| 11 | Journey friction: fallback loops, drop-off by turn | Friction analysis |
| 12 | Emerging intents: semantic clustering of fallback messages (embeddings or `ai_query`) | New-intent proposal |
| 13 | Business case: cost per contact, net savings, roadmap priorities | Monthly business review |
| 14 | Databricks AI/BI dashboard and documentation | Dashboard |
| 15 | v1.0 release, README, build log | Release |
