# Databricks notebook source
# MAGIC %md
# MAGIC # Parla · Day 12 · What are customers asking that the bot was never trained for?
# MAGIC
# MAGIC Day 7 showed the fallback rate ("Sorry, I didn't get that") jumping from ~9.5% to ~12.5% in mid-April and staying there.
# MAGIC Day 8 found 75 labelled conversations with an intent the bot does not know. Here we read the customers' own words:
# MAGIC
# MAGIC 1. Normalise the first message of every fallback conversation and count the phrases
# MAGIC 2. Find **emerging phrases**: frequent phrases that did not exist in the first weeks
# MAGIC 3. Use **Databricks AI Functions** to check them against the bot's taxonomy and name the new theme
# MAGIC 4. Measure how much of the fallback increase the new theme explains
# MAGIC
# MAGIC Run on **serverless** compute (AI Functions need it).

# COMMAND ----------

from pyspark.sql import functions as F

GOLD = "workspace.parla_gold"
MIN_CONVERSATIONS = 20          # a phrase needs at least this many conversations to count as a theme
NEW_AFTER_DAYS = 28             # "new" = first seen more than 4 weeks after the data starts

conv = (spark.table(f"{GOLD}.fct_conversations")
        .withColumn("phrase", F.regexp_replace(F.lower(F.trim("first_customer_message")), r"o\d{7}", "<order_id>")))
start_date = conv.agg(F.min("conversation_date")).first()[0]

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. What do customers write when the bot does not understand?

# COMMAND ----------

phrases = (
    conv.filter("is_fallback")
    .groupBy("phrase")
    .agg(F.count("*").alias("conversations"),
         F.min("conversation_date").alias("first_seen"),
         F.max("conversation_date").alias("last_seen"),
         F.countDistinct("week_start").alias("active_weeks"))
    .filter(F.col("conversations") >= MIN_CONVERSATIONS)
    .withColumn("is_emerging", F.col("first_seen") > F.date_add(F.lit(start_date), NEW_AFTER_DAYS))
    .orderBy(F.desc("conversations"))
)
display(phrases)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Emerging phrases

# COMMAND ----------

emerging = phrases.filter("is_emerging")
display(emerging)
emerging_list = [r.phrase for r in emerging.collect()]
print(f"{len(emerging_list)} emerging phrases, all first seen on: "
      f"{sorted({str(r.first_seen) for r in emerging.collect()})}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Ask an AI model: do these fit any intent the bot knows?
# MAGIC `ai_classify` sorts each phrase into the bot's existing intents, with "none of these" as an escape option.
# MAGIC Phrases landing in "none of these" are candidates for a **new intent**. Then `ai_query` names the new theme.
# MAGIC
# MAGIC If AI Functions are not available in your workspace region, the cell prints a note and the rest still runs.

# COMMAND ----------

taxonomy = [r.intent_name.lower() for r in spark.table(f"{GOLD}.dim_intent").filter("in_bot_taxonomy").collect()]
labels_sql = "ARRAY(" + ", ".join(f"'{t}'" for t in taxonomy + ["none of these"]) + ")"
phrases.createOrReplaceTempView("fallback_phrases")

try:
    classified = spark.sql(f"""
        SELECT phrase, conversations, is_emerging,
               ai_classify(phrase, {labels_sql}) AS ai_intent
        FROM fallback_phrases
    """).cache()
    display(classified.orderBy(F.desc("conversations")))
    ai_available = True
except Exception as e:
    print("AI Functions are not available here, so the AI steps are skipped.\n", str(e)[:300])
    classified, ai_available = None, False

# COMMAND ----------

if ai_available:
    unknown = [r.phrase for r in classified.filter("ai_intent = 'none of these'").collect()]
    prompt = ("These are messages customers of an online home-goods shop sent to its support chatbot. "
              "The chatbot did not understand them. Group them into themes. For each theme give: a short intent name "
              "in snake_case, a one-sentence description, and the likely business cause. Messages: " + " | ".join(unknown))
    themes = spark.sql("SELECT ai_query('databricks-meta-llama-3-3-70b-instruct', :p) AS themes", args={"p": prompt})
    print(themes.first()["themes"])

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. How much of the fallback jump does the new theme explain?
# MAGIC Show as a **line chart** (x = week_start, y = fallback_rate and fallback_rate_without_new_theme).

# COMMAND ----------

weekly = (
    conv.groupBy("week_start")
    .agg(F.count("*").alias("conversations"),
         F.round(F.avg(F.col("is_fallback").cast("int")), 4).alias("fallback_rate"),
         F.round(F.avg(F.when(F.col("is_fallback") & ~F.col("phrase").isin(emerging_list), 1).otherwise(0)), 4)
          .alias("fallback_rate_without_new_theme"),
         F.sum(F.when(F.col("phrase").isin(emerging_list), 1).otherwise(0)).alias("new_theme_conversations"))
    .orderBy("week_start")
)
display(weekly)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Where did the new-theme conversations end up?
# MAGIC Not all of them hit fallback: the bot routed some to an existing intent by mistake.

# COMMAND ----------

display(conv.filter(F.col("phrase").isin(emerging_list))
        .groupBy("predicted_intent")
        .agg(F.count("*").alias("conversations"),
             F.round(F.avg(F.col("is_truly_contained").cast("int")), 3).alias("true_containment"),
             F.round(F.avg("csat_score"), 2).alias("avg_csat"))
        .orderBy(F.desc("conversations")))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Save the themes for the dashboard

# COMMAND ----------

out = (classified if ai_available else phrases.withColumn("ai_intent", F.lit(None).cast("string")))
(out.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable(f"{GOLD}.fallback_phrases"))
spark.sql(f"COMMENT ON TABLE {GOLD}.fallback_phrases IS 'Parla: phrases in fallback conversations, emerging flag and AI intent check (synthetic)'")
print("Saved workspace.parla_gold.fallback_phrases")
