# NorthStar Retail: validate the Excel monthly budget and stage Silver/Gold.
# Attach lh_northstar as the default Lakehouse before running in Fabric Spark.
# This notebook does not alter the report-serving model or its existing tables.

from pyspark.sql import functions as F

SOURCE = "bronze.monthly_budget_raw"
EXPECTED_ROWS = 1920  # 12 months x 4 regions x 4 channels x 10 categories
GRAIN = ["Month", "Region", "Channel", "Category"]
REQUIRED = set(GRAIN + [
    "StoreID", "RevenueBudgetINR", "GrossMarginPctTarget",
    "InventoryTurnTarget", "FreightBudgetINR",
])

if not spark.catalog.tableExists(SOURCE):
    raise RuntimeError(f"Missing Bronze budget table: {SOURCE}")

raw = spark.table(SOURCE)
missing = REQUIRED - set(raw.columns)
if missing:
    raise RuntimeError(f"{SOURCE} lacks columns: {sorted(missing)}")

clean = raw.select(
    F.to_date(F.trim(F.col("Month").cast("string")), "yyyy-MM-dd").alias("Month"),
    F.trim(F.col("Region").cast("string")).alias("Region"),
    F.upper(F.trim(F.col("StoreID").cast("string"))).alias("StoreID"),
    F.trim(F.col("Channel").cast("string")).alias("Channel"),
    F.trim(F.col("Category").cast("string")).alias("Category"),
    F.col("RevenueBudgetINR").cast("decimal(18,2)").alias("RevenueBudgetINR"),
    F.col("GrossMarginPctTarget").cast("decimal(9,4)").alias("GrossMarginPctTarget"),
    F.col("InventoryTurnTarget").cast("decimal(9,2)").alias("InventoryTurnTarget"),
    F.col("FreightBudgetINR").cast("decimal(18,2)").alias("FreightBudgetINR"),
)

count = clean.count()
assert count == EXPECTED_ROWS, f"Budget row count changed: {count} != {EXPECTED_ROWS}"
assert clean.select(*GRAIN).distinct().count() == count, "Duplicate monthly budget grain"
assert clean.filter(
    F.col("Month").isNull()
    | (F.dayofmonth("Month") != 1)
    | F.col("Region").isNull() | (F.col("Region") == "")
    | F.col("Channel").isNull() | (F.col("Channel") == "")
    | F.col("Category").isNull() | (F.col("Category") == "")
    | (F.col("StoreID") != "ALL")
    | F.col("RevenueBudgetINR").isNull() | (F.col("RevenueBudgetINR") < 0)
    | F.col("FreightBudgetINR").isNull() | (F.col("FreightBudgetINR") < 0)
    | F.col("GrossMarginPctTarget").isNull()
    | (F.col("GrossMarginPctTarget") < 0)
    | (F.col("GrossMarginPctTarget") > 1)
    | F.col("InventoryTurnTarget").isNull()
    | (F.col("InventoryTurnTarget") <= 0)
).count() == 0, "Budget has invalid dates, labels, scope, or numeric targets"

assert clean.select("Month").distinct().count() == 12, "Expected 12 budget months"
assert clean.select("Region").distinct().count() == 4, "Expected 4 budget regions"
assert clean.select("Channel").distinct().count() == 4, "Expected 4 budget channels"
assert clean.select("Category").distinct().count() == 10, "Expected 10 budget categories"

# StoreID=ALL is an aggregate planning scope, so no store surrogate key is
# assigned. Keep Region, Channel, and Category at the source budget grain.
dates = spark.table("gold.dim_date").select("DateKey").distinct()
fact = (clean
    .withColumn("MonthDateKey", F.date_format("Month", "yyyyMMdd").cast("int"))
    .withColumn("BudgetKey", F.sha2(F.concat_ws("|", *[F.col(c).cast("string") for c in GRAIN]), 256)))
assert fact.join(dates, fact.MonthDateKey == dates.DateKey, "left_anti").count() == 0, \
    "Budget months are absent from gold.dim_date"
assert fact.select("BudgetKey").distinct().count() == count, "BudgetKey collision"

silver = clean.withColumn("SourceSystem", F.lit("Excel monthly planning"))
gold = fact.select(
    "BudgetKey", "MonthDateKey", "Month", "Region", "StoreID", "Channel",
    "Category", "RevenueBudgetINR", "GrossMarginPctTarget",
    "InventoryTurnTarget", "FreightBudgetINR",
)

spark.sql("CREATE SCHEMA IF NOT EXISTS silver")
spark.sql("CREATE SCHEMA IF NOT EXISTS gold")
silver.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("silver.stage_monthly_budget")
gold.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("gold.stage_fact_monthly_budget")

for name, frame in [("Bronze", raw), ("Silver stage", silver), ("Gold stage", gold)]:
    totals = frame.agg(
        F.count("*").alias("Rows"),
        F.sum("RevenueBudgetINR").alias("RevenueBudgetINR"),
        F.sum("FreightBudgetINR").alias("FreightBudgetINR"),
    ).first()
    print(name, totals.asDict())
