# NorthStar Retail: guarded promotion of the validated 2026 monthly budget.
# Attach lh_northstar as the default Lakehouse. Run after 08_budget_to_gold_stage.

from pyspark.sql import functions as F

stage = spark.table("gold.stage_fact_monthly_budget")
assert stage.count() == 1920, "Staged budget row count changed"
assert stage.select("BudgetKey").distinct().count() == 1920, "Duplicate budget keys"

controls = stage.agg(
    F.sum("RevenueBudgetINR").alias("Revenue"),
    F.sum("FreightBudgetINR").alias("Freight"),
).first()
assert controls.Revenue == 5704607395, "Revenue budget control changed"
assert controls.Freight == 269186719, "Freight budget control changed"

stage.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("gold.fact_monthly_budget")

served = spark.table("gold.fact_monthly_budget")
assert served.count() == 1920, "Serving budget row count mismatch"
print("gold.fact_monthly_budget promoted", served.count(), controls.asDict())
