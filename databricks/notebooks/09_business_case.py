# Databricks notebook source
# MAGIC %md
# MAGIC # Parla · Day 13 · The business case
# MAGIC
# MAGIC 1. What the bot costs, and what it really saves compared with agents
# MAGIC 2. How much the vendor's metric overstates those savings
# MAGIC 3. What each recommended fix is worth per year, with assumptions stated
# MAGIC
# MAGIC All figures are synthetic. Saving per truly contained conversation = average agent cost of an escalated conversation
# MAGIC minus the bot's cost per conversation (€0.40).

# COMMAND ----------

from pyspark.sql import functions as F
GOLD = "workspace.parla_gold"
bc = spark.table(f"{GOLD}.mart_business_case_monthly")
conv = spark.table(f"{GOLD}.fct_conversations")

days = conv.agg(F.datediff(F.max("conversation_date"), F.min("conversation_date")) + 1).first()[0]
ANNUALISE = 365 / days
print(f"Period: {days} days -> annualisation factor {ANNUALISE:.2f}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Monthly costs and savings

# COMMAND ----------

monthly = (bc.groupBy("month_start")
           .agg(F.sum("conversations").alias("conversations"),
                F.round(F.sum("total_cost_eur"), 0).alias("total_cost_eur"),
                F.round(F.sum("reported_savings_eur"), 0).alias("reported_savings_eur"),
                F.round(F.sum("true_savings_eur"), 0).alias("true_savings_eur"),
                F.round(F.sum("overstated_savings_eur"), 0).alias("overstated_savings_eur"))
           .orderBy("month_start"))
display(monthly)

# COMMAND ----------

t = bc.agg(F.sum("conversations").alias("n"), F.sum("total_cost_eur").alias("cost"),
           F.sum("reported_savings_eur").alias("rep"), F.sum("true_savings_eur").alias("tru"),
           (F.sum("agent_cost_eur") / F.sum("escalated")).alias("cost_per_escalation")).first()
saving_per_contained = t.cost_per_escalation - 0.40
print(f"Agent cost per escalated conversation: €{t.cost_per_escalation:.2f}  ->  saving per truly contained conversation: €{saving_per_contained:.2f}")
print(f"Total cost (agents + bot):   €{t.cost:,.0f}  (≈ €{t.cost * ANNUALISE:,.0f} per year)")
print(f"Savings the bot reports:     €{t.rep:,.0f}  (≈ €{t.rep * ANNUALISE:,.0f} per year)")
print(f"True savings:                €{t.tru:,.0f}  (≈ €{t.tru * ANNUALISE:,.0f} per year)")
print(f"Overstated by:               €{t.rep - t.tru:,.0f}  ({(t.rep - t.tru) / t.rep:.0%} of the reported figure)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Sizing the opportunities (per year)
# MAGIC Each line states its assumption. Change the targets below and re-run to test other scenarios.

# COMMAND ----------

def volume_and_tc(condition):
    r = conv.filter(condition).agg(F.count("*").alias("n"),
                                   F.avg(F.col("is_truly_contained").cast("int")).alias("tc")).first()
    return r.n, r.tc

overall_tc_known = conv.filter("predicted_intent NOT IN ('fallback', 'human_request')") \
                       .agg(F.avg(F.col("is_truly_contained").cast("int"))).first()[0]

phrase = F.regexp_replace(F.lower(F.trim("first_customer_message")), r"o\d{7}", "<order_id>")
voucher_cond = phrase.isin("my code spring20 doesn't work", "voucher not accepted at checkout", "spring20 gives an error",
                           "promo code not applied to my basket", "discount code says invalid")
weeks_since_promo = conv.filter("conversation_date >= '2026-04-13'").select("week_start").distinct().count()

opportunities = []

# A. Voucher intent: from ~5% to the self-service level of refund/return flows (45%)
n, tc = volume_and_tc(voucher_cond)
yearly = n / weeks_since_promo * 52
target = 0.45
opportunities.append(("Add a voucher_issue intent", f"{tc:.0%} -> {target:.0%} true containment on ~{yearly:,.0f} contacts/yr (if promotions keep this volume)",
                      yearly * (target - tc) * saving_per_contained))

# B and C. Redesign payment and delivery flows up to the average of known intents
for intent in ["payment_issue", "delivery_issue"]:
    n, tc = volume_and_tc(F.col("predicted_intent") == intent)
    yearly = n * ANNUALISE
    opportunities.append((f"Redesign {intent} flow", f"{tc:.0%} -> {overall_tc_known:.0%} true containment on ~{yearly:,.0f} contacts/yr",
                          yearly * (overall_tc_known - tc) * saving_per_contained))

# D. Roll out the new order-status flow (Day 10): €0.044 cheaper per conversation
n, _ = volume_and_tc(F.col("predicted_intent") == "order_status")
opportunities.append(("Roll out order-status flow v2", f"€0.044 lower cost on ~{n * ANNUALISE:,.0f} contacts/yr",
                      n * ANNUALISE * 0.044))

opp = spark.createDataFrame([(a, b, round(c, 0)) for a, b, c in opportunities],
                            "initiative string, assumption string, yearly_value_eur double").orderBy(F.desc("yearly_value_eur"))
display(opp)
total = sum(c for _, _, c in opportunities)
print(f"Total quantified value: ≈ €{total:,.0f} per year (+{total / (t.tru * ANNUALISE):.0%} on today's true savings)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Not in euros, but in the business case
# MAGIC - **Handover after the second fallback (Day 11):** ~11% of conversations get stuck in loops; a third leave with no answer.
# MAGIC   The value is CSAT (+~1 point for those customers) and fewer repeat contacts, which cost agents the most time.
# MAGIC - **Release guardrail (Day 9):** the French release bug cut refund recognition by ~3.7 points for two weeks; the check
# MAGIC   would have caught it ~10 days earlier. The value is avoided risk, which grows with every release.
# MAGIC - **True containment as the official KPI (Day 4):** decisions stop being based on savings that are ~35% too high.
