# Databricks notebook source
# MAGIC %md
# MAGIC # Parla · Day 9 · Monitoring: catch problems before customers report them
# MAGIC
# MAGIC Two complementary checks, both built in dbt:
# MAGIC
# MAGIC | Check | Model | Catches |
# MAGIC |---|---|---|
# MAGIC | **Daily intent monitor** | `mart_intent_monitor` | A broad shift in what customers ask or what the bot understands (last 7 days vs the 28 before) |
# MAGIC | **Release guardrail** | `mart_release_impact` | A change caused by a market-specific release, compared with markets that did not get it (difference-in-differences) |

# COMMAND ----------

from pyspark.sql import functions as F
GOLD = "workspace.parla_gold"
monitor = spark.table(f"{GOLD}.mart_intent_monitor")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Alerts raised by the daily monitor (grouped into incidents)

# COMMAND ----------

incidents = (
    monitor.filter("is_alert")
    .groupBy("market", "predicted_intent", "direction")
    .agg(F.min("conversation_date").alias("first_alert"),
         F.max("conversation_date").alias("last_alert"),
         F.count("*").alias("alert_days"),
         F.max(F.abs("z_score")).alias("max_abs_z"),
         F.max(F.abs("share_change")).alias("max_share_change"))
    .orderBy("first_alert")
)
display(incidents)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. The mid-April shift: fallback share by market (7-day rolling)
# MAGIC Tip: show this result as a **line chart** (x = conversation_date, y = recent_7d_share, series = market).

# COMMAND ----------

display(monitor.filter("predicted_intent = 'fallback'")
               .select("conversation_date", "market", "recent_7d_share", "baseline_28d_share", "z_score", "is_alert")
               .orderBy("conversation_date", "market"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Release guardrail: bot version 3.4 (France only, 18 May)

# COMMAND ----------

display(spark.table(f"{GOLD}.mart_release_impact").orderBy(F.abs("z_score").desc()))

# COMMAND ----------

# MAGIC %md
# MAGIC ### Refund-status share: France vs the other markets around the release and the hotfix
# MAGIC Show as a **line chart** (x = conversation_date, y = refund_share_7d, series = group).

# COMMAND ----------

daily = spark.table(f"{GOLD}.mart_kpis_daily")
refund = (
    daily.withColumn("group", F.when(F.col("market") == "FR", "France").otherwise("DE + AT + NL"))
    .groupBy("conversation_date", "group")
    .agg(F.sum(F.when(F.col("predicted_intent") == "refund_status", F.col("conversations")).otherwise(0)).alias("refund"),
         F.sum("conversations").alias("total"))
)
from pyspark.sql.window import Window
w = Window.partitionBy("group").orderBy("conversation_date").rowsBetween(-6, 0)
refund = (refund.withColumn("refund_share_7d", F.round(F.sum("refund").over(w) / F.sum("total").over(w), 4))
                .filter("conversation_date between '2026-04-20' and '2026-06-21'")
                .orderBy("conversation_date", "group"))
display(refund)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Turn it into a live alert
# MAGIC In Databricks: **SQL Editor → paste the query below → Save → Alerts → Create alert** on this query,
# MAGIC trigger when `alerts_today > 0`, and choose who gets notified.
# MAGIC
# MAGIC ```sql
# MAGIC SELECT COUNT(*) AS alerts_today,
# MAGIC        ARRAY_JOIN(COLLECT_LIST(CONCAT(market, ':', predicted_intent, ' ', direction)), ', ') AS details
# MAGIC FROM workspace.parla_gold.mart_intent_monitor
# MAGIC WHERE is_alert
# MAGIC   AND conversation_date = (SELECT MAX(conversation_date) FROM workspace.parla_gold.mart_intent_monitor);
# MAGIC ```
