# Databricks notebook source
# MAGIC %md
# MAGIC # Parla · Day 10 · A/B test: the new order-status flow
# MAGIC
# MAGIC **What was tested:** from 2 to 29 March 2026, conversations the bot routed to *order status* were randomly split
# MAGIC between the existing flow (**wismo_v1**, control) and a shorter new flow (**wismo_v2**).
# MAGIC
# MAGIC | | Metric |
# MAGIC |---|---|
# MAGIC | **Primary** | True containment (bot resolved and no repeat contact within 7 days) |
# MAGIC | Secondary | Bot-resolved rate (what the vendor dashboard reports), escalation rate, repeat contacts, bot turns, duration, cost |
# MAGIC | **Guardrail** | CSAT must not drop |
# MAGIC
# MAGIC Statistics use only Python's standard library (normal approximation), so nothing extra needs installing.

# COMMAND ----------

import math
from pyspark.sql import functions as F

GOLD = "workspace.parla_gold"
ab = {r["flow_variant"]: r.asDict() for r in spark.table(f"{GOLD}.mart_ab_wismo").collect()}
A, B = ab["wismo_v1"], ab["wismo_v2"]

def norm_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))

def two_proportion(x_a, n_a, x_b, n_b):
    """Difference B - A with a 95% CI (unpooled SE) and a two-sided p-value (pooled SE)."""
    p_a, p_b = x_a / n_a, x_b / n_b
    se_unpooled = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    p_pool = (x_a + x_b) / (n_a + n_b)
    se_pooled = math.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    z = (p_b - p_a) / se_pooled
    return p_a, p_b, p_b - p_a, (p_b - p_a) - 1.96 * se_unpooled, (p_b - p_a) + 1.96 * se_unpooled, 2 * (1 - norm_cdf(abs(z)))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Sample ratio check (SRM)
# MAGIC Before reading any result: did the 50/50 split actually happen? A big imbalance means the randomisation is broken
# MAGIC and the results cannot be trusted.

# COMMAND ----------

n_a, n_b = A["conversations"], B["conversations"]
expected = (n_a + n_b) / 2
chi2 = (n_a - expected) ** 2 / expected + (n_b - expected) ** 2 / expected
p_srm = 2 * (1 - norm_cdf(math.sqrt(chi2)))          # chi-square with 1 degree of freedom
print(f"v1: {n_a:,}  v2: {n_b:,}  share v2: {n_b / (n_a + n_b):.1%}")
print(f"SRM chi-square = {chi2:.2f}, p = {p_srm:.2f}  ->  {'OK, split is balanced' if p_srm > 0.01 else 'WARNING: sample ratio mismatch'}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Results

# COMMAND ----------

rows = []
for label, key in [("True containment (PRIMARY)", "truly_contained"),
                   ("Bot resolved (vendor metric)", "bot_resolved"),
                   ("Escalation rate", "escalated"),
                   ("Abandonment rate", "abandoned"),
                   ("Repeat contact within 7 days", "recontacted_7d")]:
    p_a, p_b, diff, lo, hi, p = two_proportion(A[key], n_a, B[key], n_b)
    rows.append((label, round(p_a, 4), round(p_b, 4), round(diff * 100, 2), round(lo * 100, 2), round(hi * 100, 2), round(p, 4)))

# CSAT guardrail: difference in means (Welch), using sums and sums of squares
def mean_var(s, ss, n):
    m = s / n
    return m, (ss - n * m * m) / (n - 1)
m_a, v_a = mean_var(A["csat_score_sum"], A["csat_score_sq_sum"], A["csat_responses"])
m_b, v_b = mean_var(B["csat_score_sum"], B["csat_score_sq_sum"], B["csat_responses"])
se = math.sqrt(v_a / A["csat_responses"] + v_b / B["csat_responses"])
z = (m_b - m_a) / se
rows.append(("CSAT (GUARDRAIL, mean 1-5)", round(m_a, 3), round(m_b, 3), round(m_b - m_a, 3),
             round(m_b - m_a - 1.96 * se, 3), round(m_b - m_a + 1.96 * se, 3), round(2 * (1 - norm_cdf(abs(z))), 4)))

results = spark.createDataFrame(rows, "metric string, v1 double, v2 double, difference_pts double, ci_low double, ci_high double, p_value double")
display(results)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Efficiency

# COMMAND ----------

display(spark.createDataFrame([
    ("Bot messages per conversation", A["avg_bot_messages"], B["avg_bot_messages"]),
    ("Duration (seconds)", A["avg_duration_seconds"], B["avg_duration_seconds"]),
    ("Cost per conversation (EUR)", round(A["total_cost_eur"] / n_a, 3), round(B["total_cost_eur"] / n_b, 3)),
], "metric string, v1 double, v2 double"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Was the test big enough? (power)
# MAGIC The minimum detectable effect (MDE) is the smallest true difference this test could reliably detect
# MAGIC (80% power, 5% significance).

# COMMAND ----------

p0 = A["truly_contained"] / n_a
n_per_arm = (n_a + n_b) / 2
mde = (1.96 + 0.84) * math.sqrt(2 * p0 * (1 - p0) / n_per_arm)
print(f"Baseline true containment: {p0:.1%}")
print(f"MDE with ~{n_per_arm:,.0f} conversations per arm: {mde * 100:.1f} percentage points")
for target in [0.02, 0.015]:
    n_needed = 2 * (1.96 + 0.84) ** 2 * p0 * (1 - p0) / target ** 2
    print(f"To detect {target * 100:.1f} pts: ~{n_needed:,.0f} per arm "
          f"(about {n_needed / (n_per_arm / 4):.0f} weeks at the March volume)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Is the effect consistent across segments?

# COMMAND ----------

seg = (spark.table(f"{GOLD}.mart_ab_wismo_segments")
       .groupBy("market").pivot("flow_variant").agg(
           F.round(F.sum("truly_contained") / F.sum("conversations"), 3))
       .orderBy("market"))
display(seg)
