# Dashboard (Day 14)

A Databricks **AI/BI dashboard** with three pages, built on the gold tables. Dataset queries:
`databricks/dashboard/dashboard_datasets.sql`. The exported dashboard file is saved as
`databricks/dashboard/parla_chatbot_dashboard.lvdash.json`.

## Build it (about 20 minutes)
1. Databricks → **Dashboards → Create dashboard**. Name it *Parla · Chatbot Performance*.
2. **Data** tab → **Create from SQL** → paste each query from `dashboard_datasets.sql` and rename the dataset
   (headline, weekly_trend, by_intent, fallback_by_market, nlu_quality, alerts, release_impact, value_monthly).
3. **Canvas** tab → add widgets as below (**+ Add a visualization**, choose the dataset and chart type).

### Page 1: Overview
| Widget | Dataset | Type | Settings |
|---|---|---|---|
| Conversations | headline | Counter | value: conversations |
| Reported containment | headline | Counter | value: reported_containment (format: percent) |
| **True containment** | headline | Counter | value: true_containment (percent) |
| Escalation rate | headline | Counter | value: escalation_rate (percent) |
| Average CSAT | headline | Counter | value: avg_csat |
| Reported vs true containment | weekly_trend | Line | x: week_start; y: reported_containment, true_containment |
| Fallback rate | weekly_trend | Line | x: week_start; y: fallback_rate |
| Containment by intent | by_intent | Bar | x: intent_name; y: reported_containment, true_containment |

### Page 2: Quality & monitoring
| Widget | Dataset | Type | Settings |
|---|---|---|---|
| Fallback share by market (7 days) | fallback_by_market | Line | x: conversation_date; y: fallback_share_7d; color: market |
| Precision and recall by intent | nlu_quality | Bar | x: intent; y: precision, recall |
| Monitor incidents | alerts | Table | all columns |
| Release guardrail | release_impact | Table | all columns, sort by z_score |

### Page 3: Value
| Widget | Dataset | Type | Settings |
|---|---|---|---|
| Reported vs true savings | value_monthly | Bar (grouped) | x: month_start; y: reported_savings_eur, true_savings_eur |
| Monthly cost and savings | value_monthly | Table | all columns |

4. Add a text box at the top of each page with the main finding (see below), then **Publish**.
5. Save it in the repo: dashboard **⋮ → Export** → save the `.lvdash.json` file as
   `databricks/dashboard/parla_chatbot_dashboard.lvdash.json`, and take screenshots of each page into `docs/images/`.

## Text boxes
- **Overview:** "The bot resolves 38% of conversations, not the 58% its dashboard reports. Fallback jumped in mid-April
  when customers started asking about the SPRING20 voucher code."
- **Quality & monitoring:** "Intent accuracy is 84%. Voucher questions are 0% recognised. Release 3.4 cut French
  refund recognition by 3.7 points until the 1 June hotfix."
- **Value:** "True savings are about €296k a year, a third less than reported. Four fixes are worth about €44.5k a year."
