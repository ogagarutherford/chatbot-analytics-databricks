# Changelog

## v1.0.0 (December 2026)

First complete release of Parla, customer-service chatbot analytics on Databricks (synthetic data).

### Data and platform
- Synthetic data generator (seed 11): 117,019 conversations, 903,346 messages, 3,000 human labels, 5 hidden stories.
- Databricks Free Edition: Unity Catalog schemas for landing, bronze, silver and gold; landing Volume.
- Bronze (PySpark, 11 checks) and silver (PySpark, business rules, 8 checks) Delta layers.

### dbt (dbt-databricks)
- 23 models: 7 staging views, a star schema (2 facts, 3 dimensions) and 11 analytical marts; 2 seeds; 88 tests.

### Analyses (notebooks 04–09)
- True vs reported containment (37.6% vs 57.9%).
- NLU accuracy: confusion matrix, precision/recall with Wilson intervals, calibration, clarification threshold.
- Monitoring: 7-day vs 28-day intent monitor; release guardrail with difference-in-differences.
- A/B test read-out: SRM, confidence intervals, CSAT guardrail, power, segments.
- Conversation friction: turn funnel, fallback loops, escalation reasons.
- Emerging intents with Databricks AI Functions (`ai_classify`, `ai_query`).
- Business case and monthly business review.

### Reporting
- Three-page Databricks AI/BI dashboard and a full README.

### Fixes during development
- Parquet timestamps saved in microseconds for Databricks SQL.
- Every division made safe for ANSI mode (`NULLIF`).
