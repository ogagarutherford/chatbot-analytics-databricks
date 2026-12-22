# Databricks notebook source
# MAGIC %md
# MAGIC # Parla · Day 8 · How accurate is intent recognition?
# MAGIC
# MAGIC The bot's NLU model predicts an **intent** for every conversation. QA reviewers labelled a random sample of
# MAGIC **3,000 conversations** with the true intent. This notebook compares the two:
# MAGIC
# MAGIC 1. Overall accuracy, with a confidence interval
# MAGIC 2. The confusion matrix: which intents get mistaken for which
# MAGIC 3. Precision and recall per intent
# MAGIC 4. Is the model's confidence score trustworthy? (calibration)
# MAGIC 5. What confidence threshold should trigger a clarifying question?
# MAGIC
# MAGIC Source tables: `workspace.parla_gold.fct_conversations`, `mart_nlu_confusion`, `mart_nlu_intent_metrics` (built by dbt).

# COMMAND ----------

from pyspark.sql import functions as F
import math

GOLD = "workspace.parla_gold"
labelled = spark.table(f"{GOLD}.fct_conversations").filter("is_labelled")

n = labelled.count()
correct = labelled.filter("is_intent_correct").count()
p = correct / n
z = 1.96
centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
print(f"Labelled conversations: {n:,}")
print(f"Overall intent accuracy: {p:.1%}  (95% CI {centre - half:.1%} – {centre + half:.1%})")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Confusion matrix
# MAGIC Rows = true intent (QA label), columns = what the bot predicted. The diagonal is correct.
# MAGIC Tip: in the result below, click **+ → Visualization → Heatmap** for a picture.

# COMMAND ----------

confusion = spark.table(f"{GOLD}.mart_nlu_confusion")
matrix = (confusion.groupBy("true_intent").pivot("predicted_intent").sum("conversations")
          .na.fill(0).orderBy("true_intent"))
display(matrix)

# COMMAND ----------

# MAGIC %md
# MAGIC ### The biggest mistakes

# COMMAND ----------

display(confusion.filter("NOT is_correct").orderBy(F.desc("conversations")).limit(10))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Precision and recall per intent
# MAGIC - **Precision:** when the bot says "X", how often is it really X?
# MAGIC - **Recall:** of the real X conversations, how many did the bot catch?
# MAGIC - The Wilson interval shows how sure we can be, given how many labelled examples each intent has.

# COMMAND ----------

display(spark.table(f"{GOLD}.mart_nlu_intent_metrics").orderBy(F.desc("actual_count")))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Calibration: does a high confidence score mean a correct answer?

# COMMAND ----------

calibration = (
    labelled.withColumn("confidence_bucket", F.floor(F.col("nlu_confidence") * 10) / 10)
    .groupBy("confidence_bucket")
    .agg(F.count("*").alias("conversations"),
         F.round(F.avg(F.col("is_intent_correct").cast("int")), 3).alias("accuracy"))
    .orderBy("confidence_bucket")
)
display(calibration)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Choosing a clarification threshold
# MAGIC If confidence is below a threshold, the bot could ask "Did you mean …?" instead of answering.
# MAGIC For each threshold: what share of conversations would get a clarifying question, and how accurate are the rest?

# COMMAND ----------

rows = []
for t in [0.3, 0.4, 0.5, 0.6, 0.7]:
    below = labelled.filter(F.col("nlu_confidence") < t)
    above = labelled.filter(F.col("nlu_confidence") >= t)
    n_below, n_above = below.count(), above.count()
    rows.append((t,
                 round(n_below / n, 3),
                 round(below.filter("is_intent_correct").count() / max(n_below, 1), 3),
                 round(above.filter("is_intent_correct").count() / max(n_above, 1), 3)))
display(spark.createDataFrame(rows, "threshold double, share_asked_to_clarify double, accuracy_below double, accuracy_above double"))
