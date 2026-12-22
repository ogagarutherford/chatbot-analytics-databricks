# Databricks notebook source
# MAGIC %md
# MAGIC # Parla · Day 3 · Bronze layer
# MAGIC
# MAGIC Loads the 7 raw Parquet files from the landing Volume into **Delta tables** in `workspace.parla_bronze`.
# MAGIC
# MAGIC **Bronze rule:** keep the data exactly as it arrived. No cleaning, no renaming, no filtering.
# MAGIC We only add two audit columns so every row can be traced back to its file and load time:
# MAGIC
# MAGIC | Column | Meaning |
# MAGIC |---|---|
# MAGIC | `_source_file` | Full path of the file the row came from |
# MAGIC | `_ingested_at` | When this load ran (UTC) |
# MAGIC
# MAGIC Run on **serverless** compute. Re-running is safe: each table is overwritten (Delta keeps the old version in its history).

# COMMAND ----------

CATALOG = "workspace"
BRONZE = f"{CATALOG}.parla_bronze"
LANDING = "/Volumes/workspace/parla_raw/landing"

# Expected row counts from scripts/generate_data.py (seed 11)
EXPECTED = {
    "customers": 25_000,
    "orders": 70_958,
    "conversations": 117_019,
    "messages": 903_346,
    "intent_labels": 3_000,
    "agents": 60,
    "bot_releases": 5,
}

DESCRIPTIONS = {
    "customers": "Parla bronze: customers of the fictional retailer (synthetic)",
    "orders": "Parla bronze: customer orders (synthetic)",
    "conversations": "Parla bronze: one row per chatbot conversation (synthetic)",
    "messages": "Parla bronze: chat transcript messages, customer and bot turns (synthetic)",
    "intent_labels": "Parla bronze: human-labelled true intent for a 3,000-conversation sample (synthetic)",
    "agents": "Parla bronze: support agents, team and hourly cost (synthetic)",
    "bot_releases": "Parla bronze: chatbot release history (synthetic)",
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Load each file into a Delta table

# COMMAND ----------

from pyspark.sql import functions as F

load_log = []
for table, expected in EXPECTED.items():
    df = (
        spark.read.parquet(f"{LANDING}/{table}.parquet")
        .withColumn("_source_file", F.col("_metadata.file_path"))
        .withColumn("_ingested_at", F.current_timestamp())
    )
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(f"{BRONZE}.{table}")
    )
    spark.sql(f"COMMENT ON TABLE {BRONZE}.{table} IS '{DESCRIPTIONS[table]}'")
    actual = spark.table(f"{BRONZE}.{table}").count()
    load_log.append((table, expected, actual, actual == expected))
    print(f"{table:15s} expected {expected:>9,}  loaded {actual:>9,}  {'OK' if actual == expected else 'MISMATCH'}")

display(spark.createDataFrame(load_log, "table string, expected long, loaded long, matches boolean"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Data-quality checks on bronze
# MAGIC
# MAGIC Bronze is not cleaned, but we still check that it is **complete and consistent** before building on it:
# MAGIC - keys are never null and are unique
# MAGIC - every message, label and order belongs to a known parent record

# COMMAND ----------

checks = {
    # name: SQL returning a single number of FAILING rows (0 = pass)
    "customers: customer_id unique": f"SELECT COUNT(*) - COUNT(DISTINCT customer_id) FROM {BRONZE}.customers",
    "orders: order_id unique": f"SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM {BRONZE}.orders",
    "conversations: conversation_id unique": f"SELECT COUNT(*) - COUNT(DISTINCT conversation_id) FROM {BRONZE}.conversations",
    "conversations: no null keys": f"SELECT COUNT(*) FROM {BRONZE}.conversations WHERE conversation_id IS NULL OR customer_id IS NULL OR started_at IS NULL",
    "messages: (conversation_id, message_seq) unique": f"""
        SELECT COUNT(*) FROM (SELECT conversation_id, message_seq, COUNT(*) n FROM {BRONZE}.messages
        GROUP BY ALL HAVING n > 1)""",
    "messages: belong to a conversation": f"""
        SELECT COUNT(*) FROM {BRONZE}.messages m
        LEFT ANTI JOIN {BRONZE}.conversations c ON m.conversation_id = c.conversation_id""",
    "intent_labels: belong to a conversation": f"""
        SELECT COUNT(*) FROM {BRONZE}.intent_labels l
        LEFT ANTI JOIN {BRONZE}.conversations c ON l.conversation_id = c.conversation_id""",
    "conversations: customer exists": f"""
        SELECT COUNT(*) FROM {BRONZE}.conversations c
        LEFT ANTI JOIN {BRONZE}.customers k ON c.customer_id = k.customer_id""",
    "conversations: linked order exists": f"""
        SELECT COUNT(*) FROM {BRONZE}.conversations c
        LEFT ANTI JOIN {BRONZE}.orders o ON c.order_id = o.order_id
        WHERE c.order_id IS NOT NULL""",
    "conversations: ended_at >= started_at": f"SELECT COUNT(*) FROM {BRONZE}.conversations WHERE ended_at < started_at",
    "conversations: csat_score in 1-5 or null": f"SELECT COUNT(*) FROM {BRONZE}.conversations WHERE csat_score IS NOT NULL AND csat_score NOT BETWEEN 1 AND 5",
}

results = []
for name, sql in checks.items():
    failing = spark.sql(sql).collect()[0][0]
    results.append((name, int(failing), failing == 0))

display(spark.createDataFrame(results, "check string, failing_rows long, passed boolean"))
assert all(r[2] for r in results), "At least one bronze check failed: see the table above"
print(f"All {len(results)} bronze checks passed.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Delta Lake in action: history and time travel
# MAGIC Every write creates a new table version. Re-run the load cell and you will see version 1, 2, …

# COMMAND ----------

display(spark.sql(f"DESCRIBE HISTORY {BRONZE}.conversations").select("version", "timestamp", "operation", "operationMetrics"))

# COMMAND ----------

# Read the first version of the table, even after later overwrites
v0 = spark.read.option("versionAsOf", 0).table(f"{BRONZE}.conversations")
print(f"conversations at version 0: {v0.count():,} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. First look at bronze with SQL

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT market,
# MAGIC        COUNT(*)                                                   AS conversations,
# MAGIC        ROUND(AVG(CASE WHEN bot_marked_resolved THEN 1 ELSE 0 END), 3)      AS reported_containment,
# MAGIC        ROUND(AVG(CASE WHEN outcome = 'bot_resolved' THEN 1 ELSE 0 END), 3) AS bot_resolved_share,
# MAGIC        ROUND(AVG(CASE WHEN predicted_intent = 'fallback' THEN 1 ELSE 0 END), 3) AS fallback_rate,
# MAGIC        ROUND(AVG(csat_score), 2)                                  AS avg_csat
# MAGIC FROM workspace.parla_bronze.conversations
# MAGIC GROUP BY market
# MAGIC ORDER BY conversations DESC;
