# Parla: Customer-Service Chatbot Analytics on Databricks

**Status:** v1.0 (released December 2026) · **Data:** 100% synthetic · **Stack:** Databricks (Unity Catalog, Delta Lake,
PySpark, serverless SQL, AI Functions, AI/BI dashboards) · dbt Core with dbt-databricks · Python · GitHub

Parla is the support chatbot of a fictional European online home-goods retailer (Germany, Austria, the Netherlands,
France). This project builds a chatbot analytics capability end to end and answers what a CX Automation team asks:
how much does the bot **really** resolve, where does it fail, what broke, what worked, and what is it worth?

## Key findings (Jan–Jun 2026, 117,019 conversations)

| Question | Answer |
|---|---|
| How much does the bot really resolve? | **37.6% true containment** vs 57.9% reported: the bot overstates its own success by about 20 points |
| How accurate is intent recognition? | **84.0%** on 3,000 human-labelled conversations (95% CI 82.7–85.3%) |
| Why did fallback jump in April? | A **voucher-code problem** from the SPRING20 promotion (13 April): a need missing from the taxonomy, found with AI Functions |
| Did a release break anything? | Yes: **release 3.4 (France)** cut refund recognition by 3.7 points (DiD, z = −4.3) until the 1 June hotfix |
| Did the new order-status flow win? | Shorter (−20% messages) and cheaper (−5%), no CSAT harm; **true containment gain (+1.5 pts) not significant**: the test was underpowered |
| Where do conversations fail? | 11% get stuck in fallback loops: 5% resolved, a third abandon, CSAT −1 point |
| What is it worth? | **≈ €296k a year in true savings**, 35% below what the bot reports; four fixes add ≈ €44.5k a year |

## Architecture

```mermaid
flowchart LR
    A[Python generator<br/>7 Parquet files] --> B[Unity Catalog Volume<br/>parla_raw.landing]
    B --> C[Bronze Delta<br/>PySpark, 11 checks]
    C --> D[Silver Delta<br/>PySpark, business rules, 8 checks]
    D --> E[dbt staging<br/>7 views]
    E --> F[dbt gold<br/>star schema + 11 analytical marts]
    F --> G[Notebooks<br/>NLU, monitoring, A/B, friction,<br/>AI Functions, business case]
    F --> H[AI/BI dashboard]
```

| Layer | Where | What |
|---|---|---|
| Landing | `workspace.parla_raw` | Volume with the raw Parquet files |
| Bronze | `workspace.parla_bronze` | Raw Delta tables + audit columns (`02_bronze_load.py`) |
| Silver | `workspace.parla_silver` | Clean tables; true containment, repeat contacts, transcript stats, cost (`03_silver_transform.py`) |
| Staging | `workspace.parla_staging` | 7 dbt views |
| Gold | `workspace.parla_gold` | 2 facts, 3 dimensions, 11 analytical marts, 2 seeds |

**Quality:** 19 PySpark checks in bronze and silver, and **88 dbt tests** (keys, accepted values, relationships, and singular
tests that reconcile KPI tables back to the fact table).

## Repository

```
scripts/generate_data.py          synthetic data (seed 11)
databricks/00_setup.sql           schemas and Volume
databricks/notebooks/             02 bronze · 03 silver · 04 NLU accuracy · 05 monitoring · 06 A/B test
                                  07 friction · 08 emerging intents (AI Functions) · 09 business case
databricks/dashboard/             dashboard datasets (+ exported .lvdash.json)
dbt/                              staging, marts, seeds, tests, analyses
docs/                             one write-up per analysis + monthly business review
```

## Analyses

| Day | Topic | Write-up |
|---|---|---|
| 4 | Reported vs true containment | `docs/silver_layer.md` |
| 7 | KPI layer and first findings | `docs/kpi_layer.md` |
| 8 | NLU accuracy: confusion matrix, precision/recall, calibration | `docs/nlu_accuracy.md` |
| 9 | Monitoring and release guardrail (difference-in-differences) | `docs/monitoring.md` |
| 10 | A/B test: SRM, CIs, guardrail, power | `docs/ab_test_wismo.md` |
| 11 | Conversation friction | `docs/friction.md` |
| 12 | Emerging intents with AI Functions | `docs/emerging_intents.md` |
| 13 | Business case and MBR | `docs/business_case.md`, `docs/monthly_business_review.md` |
| 14 | Dashboard | `docs/dashboard.md` |

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_data.py                       # data/raw/*.parquet
# Databricks: run databricks/00_setup.sql, upload data/raw to the Volume, run notebooks 02 and 03
cp .env.example .env                                  # add host, HTTP path, token
set -a && source .env && set +a
cd dbt && dbt seed && dbt build                       # 23 models, 2 seeds, 88 tests
# Databricks: run notebooks 04–09, build the dashboard (docs/dashboard.md)
```

## Lessons learned
- **pandas writes nanosecond timestamps; Databricks SQL reads only micro- and milliseconds.** Fixed at the source with `coerce_timestamps="us"`.
- **Databricks SQL runs in ANSI mode:** division by zero is an error, not NULL. Every divisor uses `NULLIF`, and local tests run with ANSI on.
- **Store counts, not rates,** in KPI tables, so any level can be aggregated correctly.
- **A monitor's threshold is a trade-off:** z ≥ 3 raised 26 alert groups (mostly noise), z ≥ 4 raised 7. A release-specific guardrail catches what the broad monitor misses.

## Build log
A day-by-day build log (PDF) is attached to the v1.0.0 GitHub release and saved in `docs/`.
