# Databricks notebook source
# MAGIC %md
# MAGIC # Parla · Day 4 · Silver layer
# MAGIC
# MAGIC Turns the raw bronze tables into **clean, typed and enriched** tables in `workspace.parla_silver`.
# MAGIC
# MAGIC | Silver table | What is added |
# MAGIC |---|---|
# MAGIC | `messages` | Cleaned text, fallback-reply flag, "asked for a human" flag, seconds since previous message |
# MAGIC | `conversations` | Date parts, duration, outcome flags, **repeat contacts within 7 days**, **true containment**, transcript stats, agent cost |
# MAGIC | `customers`, `orders`, `agents`, `bot_releases`, `intent_labels` | Correct types, trimmed text, audit columns dropped |
# MAGIC
# MAGIC The key business logic lives here: a conversation only counts as **truly contained** if the bot resolved it
# MAGIC **and** the same customer did not come back within 7 days.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

BRONZE, SILVER = "workspace.parla_bronze", "workspace.parla_silver"
FALLBACK_REPLY = "Sorry, I didn't quite get that. Could you rephrase?"
AGENT_REQUEST_PATTERN = r"(agent|human|real person|speak to someone)"
RECONTACT_WINDOW_DAYS = 7
BOT_COST_PER_CONVERSATION_EUR = 0.40

def save(df, name, comment):
    (df.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
       .saveAsTable(f"{SILVER}.{name}"))
    spark.sql(f"COMMENT ON TABLE {SILVER}.{name} IS '{comment}'")
    print(f"{name:15s} {spark.table(f'{SILVER}.{name}').count():>9,} rows")

AUDIT = ["_source_file", "_ingested_at"]

def epoch_seconds(col):
    """Seconds since 1970 for a TIMESTAMP_NTZ column (NTZ cannot be cast to a number directly)."""
    return F.col(col).cast("timestamp").cast("long")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Reference tables: types and tidy text

# COMMAND ----------

customers = (spark.table(f"{BRONZE}.customers").drop(*AUDIT)
             .withColumn("signup_date", F.to_date("signup_date")))
save(customers, "customers", "Parla silver: customers (synthetic)")

orders = (spark.table(f"{BRONZE}.orders").drop(*AUDIT)
          .withColumn("order_date", F.to_date("order_ts"))
          .withColumn("order_value_eur", F.col("order_value_eur").cast("decimal(10,2)")))
save(orders, "orders", "Parla silver: orders (synthetic)")

agents = (spark.table(f"{BRONZE}.agents").drop(*AUDIT)
          .withColumn("cost_per_hour_eur", F.col("cost_per_hour_eur").cast("decimal(6,2)")))
save(agents, "agents", "Parla silver: support agents (synthetic)")

bot_releases = (spark.table(f"{BRONZE}.bot_releases").drop(*AUDIT)
                .withColumn("release_date", F.to_date("release_date"))
                .withColumn("markets", F.split("markets", ",")))
save(bot_releases, "bot_releases", "Parla silver: chatbot releases; markets as an array (synthetic)")

intent_labels = (spark.table(f"{BRONZE}.intent_labels").drop(*AUDIT)
                 .withColumn("human_intent", F.lower(F.trim("human_intent"))))
save(intent_labels, "intent_labels", "Parla silver: human-labelled intents (synthetic)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Messages: clean text and flag key events

# COMMAND ----------

w_msg = Window.partitionBy("conversation_id").orderBy("message_seq")

messages = (
    spark.table(f"{BRONZE}.messages").drop(*AUDIT)
    .withColumn("text", F.trim("text"))
    .withColumn("text_clean", F.regexp_replace(F.lower("text"), r"[^a-z0-9 ]", ""))
    .withColumn("text_length", F.length("text"))
    .withColumn("is_fallback_reply", (F.col("sender") == "bot") & (F.col("text") == FALLBACK_REPLY))
    .withColumn("is_agent_request",
                (F.col("sender") == "customer") & F.lower("text").rlike(AGENT_REQUEST_PATTERN))
    .withColumn("seconds_since_previous",
                epoch_seconds("sent_at") - F.lag(epoch_seconds("sent_at")).over(w_msg))
)
save(messages, "messages", "Parla silver: cleaned chat messages with event flags (synthetic)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Transcript statistics per conversation

# COMMAND ----------

msg = spark.table(f"{SILVER}.messages")
first_customer_msg = (msg.filter("sender = 'customer'")
                      .withColumn("rn", F.row_number().over(w_msg))
                      .filter("rn = 1")
                      .select("conversation_id", F.col("text").alias("first_customer_message")))

transcript_stats = (
    msg.groupBy("conversation_id").agg(
        F.count("*").alias("n_messages"),
        F.sum(F.when(F.col("sender") == "customer", 1).otherwise(0)).alias("n_customer_messages"),
        F.sum(F.when(F.col("sender") == "bot", 1).otherwise(0)).alias("n_bot_messages"),
        F.sum(F.col("is_fallback_reply").cast("int")).alias("n_fallback_replies"),
        F.max(F.col("is_agent_request").cast("int")).cast("boolean").alias("customer_asked_for_agent"),
        F.round(F.avg(F.when(F.col("sender") == "bot", F.col("seconds_since_previous"))), 1).alias("avg_bot_reply_seconds"),
    )
    .withColumn("had_fallback_loop", F.col("n_fallback_replies") >= 2)
    .join(first_customer_msg, "conversation_id", "left")
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Conversations: flags, repeat contacts, true containment, cost

# COMMAND ----------

w_cust = Window.partitionBy("customer_id").orderBy("started_at", "conversation_id")
recontact_limit = F.expr(f"INTERVAL {RECONTACT_WINDOW_DAYS} DAYS")

conv = (
    spark.table(f"{BRONZE}.conversations").drop(*AUDIT, "_rescued_data")
    # dates and time parts
    .withColumn("conversation_date", F.to_date("started_at"))
    .withColumn("week_start", F.date_trunc("week", "started_at").cast("date"))
    .withColumn("hour_of_day", F.hour("started_at"))
    .withColumn("duration_seconds", epoch_seconds("ended_at") - epoch_seconds("started_at"))
    # outcome flags
    .withColumn("is_bot_resolved", F.col("outcome") == "bot_resolved")
    .withColumn("is_escalated", F.col("outcome") == "escalated")
    .withColumn("is_abandoned", F.col("outcome") == "abandoned")
    .withColumn("is_fallback", F.col("predicted_intent") == "fallback")
    .withColumn("is_falsely_marked_resolved", F.col("bot_marked_resolved") & (F.col("outcome") != "bot_resolved"))
    # CSAT
    .withColumn("csat_score", F.col("csat_score").cast("int"))
    .withColumn("csat_responded", F.col("csat_score").isNotNull())
    .withColumn("csat_positive", F.when(F.col("csat_score").isNotNull(), F.col("csat_score") >= 4))
    # repeat contacts from the same customer
    .withColumn("next_conversation_id", F.lead("conversation_id").over(w_cust))
    .withColumn("next_started_at", F.lead("started_at").over(w_cust))
    .withColumn("previous_ended_at", F.lag("ended_at").over(w_cust))
    .withColumn("has_recontact_7d",
                F.coalesce(F.col("next_started_at") <= F.col("ended_at") + recontact_limit, F.lit(False)))
    .withColumn("is_repeat_contact_7d",
                F.coalesce(F.col("started_at") <= F.col("previous_ended_at") + recontact_limit, F.lit(False)))
    # the headline KPI
    .withColumn("is_truly_contained", F.col("is_bot_resolved") & ~F.col("has_recontact_7d"))
    .drop("next_started_at", "previous_ended_at")
)

agent_cost = spark.table(f"{SILVER}.agents").select("agent_id", "team", "cost_per_hour_eur")
conversations = (
    conv.join(agent_cost, "agent_id", "left")
    .withColumn("agent_cost_eur",
                F.round(F.coalesce(F.col("agent_handle_time_sec"), F.lit(0)) / 3600 * F.coalesce(F.col("cost_per_hour_eur"), F.lit(0)), 2))
    .withColumn("bot_cost_eur", F.lit(BOT_COST_PER_CONVERSATION_EUR))
    .withColumnRenamed("team", "agent_team")
    .drop("cost_per_hour_eur")
    .join(transcript_stats, "conversation_id", "left")
)
save(conversations, "conversations", "Parla silver: enriched conversations with repeat contacts, true containment and cost (synthetic)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Checks: silver must keep every bronze row, and the new logic must be sensible

# COMMAND ----------

checks = {
    "conversations: same row count as bronze":
        f"SELECT ABS((SELECT COUNT(*) FROM {SILVER}.conversations) - (SELECT COUNT(*) FROM {BRONZE}.conversations))",
    "messages: same row count as bronze":
        f"SELECT ABS((SELECT COUNT(*) FROM {SILVER}.messages) - (SELECT COUNT(*) FROM {BRONZE}.messages))",
    "conversations: conversation_id still unique":
        f"SELECT COUNT(*) - COUNT(DISTINCT conversation_id) FROM {SILVER}.conversations",
    "conversations: every row has transcript stats":
        f"SELECT COUNT(*) FROM {SILVER}.conversations WHERE n_messages IS NULL",
    "conversations: truly contained only if bot resolved":
        f"SELECT COUNT(*) FROM {SILVER}.conversations WHERE is_truly_contained AND NOT is_bot_resolved",
    "conversations: escalated rows have an agent":
        f"SELECT COUNT(*) FROM {SILVER}.conversations WHERE is_escalated AND agent_id IS NULL",
    "conversations: duration is not negative":
        f"SELECT COUNT(*) FROM {SILVER}.conversations WHERE duration_seconds < 0",
    "conversations: exactly one outcome flag per row":
        f"SELECT COUNT(*) FROM {SILVER}.conversations WHERE CAST(is_bot_resolved AS INT) + CAST(is_escalated AS INT) + CAST(is_abandoned AS INT) <> 1",
}
results = [(n, int(spark.sql(q).collect()[0][0])) for n, q in checks.items()]
display(spark.createDataFrame([(n, f, f == 0) for n, f in results], "check string, failing_rows long, passed boolean"))
assert all(f == 0 for _, f in results), "A silver check failed: see the table above"
print(f"All {len(results)} silver checks passed.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. The first real finding: reported vs true containment

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT
# MAGIC   COUNT(*)                                                       AS conversations,
# MAGIC   ROUND(AVG(CAST(bot_marked_resolved AS INT)), 3)                AS reported_containment,
# MAGIC   ROUND(AVG(CAST(is_bot_resolved AS INT)), 3)                    AS bot_resolved_share,
# MAGIC   ROUND(AVG(CAST(is_truly_contained AS INT)), 3)                 AS true_containment,
# MAGIC   ROUND(AVG(CAST(is_falsely_marked_resolved AS INT)), 3)         AS falsely_marked_resolved,
# MAGIC   ROUND(AVG(CAST(has_recontact_7d AS INT)), 3)                   AS recontact_rate_7d,
# MAGIC   ROUND(AVG(CAST(had_fallback_loop AS INT)), 3)                  AS fallback_loop_rate,
# MAGIC   ROUND(AVG(CAST(customer_asked_for_agent AS INT)), 3)           AS asked_for_agent_rate
# MAGIC FROM workspace.parla_silver.conversations;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Same view by month: does the gap change over time?
# MAGIC SELECT DATE_TRUNC('month', conversation_date)                   AS month,
# MAGIC        ROUND(AVG(CAST(bot_marked_resolved AS INT)), 3)          AS reported_containment,
# MAGIC        ROUND(AVG(CAST(is_truly_contained AS INT)), 3)           AS true_containment
# MAGIC FROM workspace.parla_silver.conversations
# MAGIC GROUP BY 1 ORDER BY 1;
