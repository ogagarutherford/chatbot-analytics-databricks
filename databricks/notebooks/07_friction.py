# Databricks notebook source
# MAGIC %md
# MAGIC # Parla · Day 11 · Where do conversations go wrong?
# MAGIC
# MAGIC 1. **Length funnel:** how far conversations get, and how they end at each turn
# MAGIC 2. **Fallback loops:** what repeated "Sorry, I didn't get that" does to outcomes and satisfaction
# MAGIC 3. **Why customers end up with an agent:** escalation reasons, their CSAT and handle time
# MAGIC 4. **Where customers give up:** abandonment by intent
# MAGIC 5. **What a smarter handoff rule could save**

# COMMAND ----------

from pyspark.sql import functions as F
GOLD = "workspace.parla_gold"
conv = spark.table(f"{GOLD}.fct_conversations")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Length funnel
# MAGIC Show as a **bar chart** (x = turn_number, y = ended_resolved / ended_escalated / ended_abandoned, stacked).

# COMMAND ----------

funnel = (spark.table(f"{GOLD}.mart_turn_dropoff")
          .withColumn("share_resolved_when_ending",
                      F.expr("round(ended_resolved / nullif(conversations_ending_here, 0), 3)"))
          .orderBy("turn_number"))
display(funnel)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Fallback loops

# COMMAND ----------

display(spark.table(f"{GOLD}.mart_fallback_friction").orderBy("fallback_replies"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Escalation reasons: which handoffs hurt most?

# COMMAND ----------

display(conv.filter("is_escalated")
        .groupBy("escalation_reason")
        .agg(F.count("*").alias("conversations"),
             F.round(F.avg("csat_score"), 2).alias("avg_csat"),
             F.round(F.avg("agent_handle_time_sec") / 60, 1).alias("avg_handle_time_min"),
             F.round(F.sum("agent_cost_eur"), 0).alias("agent_cost_eur"))
        .orderBy(F.desc("conversations")))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Where customers give up (abandonment) by predicted intent

# COMMAND ----------

display(conv.groupBy("predicted_intent")
        .agg(F.count("*").alias("conversations"),
             F.round(F.avg(F.col("is_abandoned").cast("int")), 3).alias("abandonment_rate"),
             F.round(F.avg(F.col("is_truly_contained").cast("int")), 3).alias("true_containment"),
             F.round(F.avg("csat_score"), 2).alias("avg_csat"))
        .orderBy(F.desc("abandonment_rate")))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Sizing a fix: hand over after the second "didn't get that"
# MAGIC Conversations with 3 or more fallback replies are almost never solved by the bot. If the bot offered an agent (or a
# MAGIC menu of options) after the second fallback, how much customer time would be saved?

# COMMAND ----------

loops = conv.filter("n_fallback_replies >= 3")
others = conv.filter("n_fallback_replies = 0")
n_loops = loops.count()
loop_secs = loops.agg(F.avg("duration_seconds")).first()[0]
normal_secs = others.agg(F.avg("duration_seconds")).first()[0]
abandon_loops = loops.agg(F.avg(F.col("is_abandoned").cast("int"))).first()[0]
print(f"Conversations with 3+ fallback replies: {n_loops:,} ({n_loops / conv.count():.1%} of all)")
print(f"Average duration: {loop_secs / 60:.1f} min vs {normal_secs / 60:.1f} min without fallback")
print(f"Abandoned without any answer: {abandon_loops:.0%}  (~{n_loops * abandon_loops:,.0f} customers)")
print(f"Customer time spent in loops beyond a normal conversation: ~{n_loops * (loop_secs - normal_secs) / 3600:,.0f} hours")
