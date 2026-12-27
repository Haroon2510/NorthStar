# NorthStar Retail: publish quality evidence for the operational Silver stage.
# Run after 03_operational_silver with lh_northstar attached.

from uuid import uuid4
from pyspark.sql import functions as F

exceptions = spark.table("silver.dq_exceptions_operational_stage")
reconciliation = spark.table("silver.dq_reconciliation_operational_stage")
expected = {"customers", "inventory", "supplier_purchase_orders", "shipments"}
actual = {row.Dataset for row in reconciliation.select("Dataset").collect()}
assert actual == expected, f"Unexpected reconciliation datasets: {actual}"

bad_counts = reconciliation.filter(
    F.col("BronzeRows") != F.col("StageRows") + F.col("DuplicateRows")
).count()
assert bad_counts == 0, "Bronze-to-stage counts do not reconcile"
assert reconciliation.filter(F.col("StageRows") != F.col("CurrentSilverRows")).count() == 0, \
    "Staged row counts differ from current report-serving Silver"
assert exceptions.filter(F.col("RuleID") == "JOIN_DATE_INVALID").count() == 0, \
    "Customer join dates require investigation"

summary = (exceptions.groupBy("Dataset", "RuleID", "Severity")
    .agg(F.count("*").alias("ViolationCount"))
    .withColumn("PublishedUTC", F.current_timestamp()))
summary.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("silver.dq_summary_operational")

# High and critical violations require review. The complete staged rows remain
# separate; this table does not silently remove or alter report-serving data.
quarantine = (exceptions.filter(F.col("Severity").isin("high", "critical"))
    .withColumn("Disposition", F.lit("REVIEW")))
quarantine.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("silver.dq_quarantine_operational")

run_id = str(uuid4())
run = (spark.createDataFrame([(run_id, "operational_silver", "PASS")],
    ["RunID", "ProcessName", "Status"])
    .withColumn("RunUTC", F.current_timestamp())
    .withColumn("DatasetCount", F.lit(len(expected)))
    .withColumn("BronzeRows", F.lit(reconciliation.agg(F.sum("BronzeRows")).first()[0]))
    .withColumn("StageRows", F.lit(reconciliation.agg(F.sum("StageRows")).first()[0]))
    .withColumn("ViolationCount", F.lit(exceptions.count())))
run.write.format("delta").mode("append").saveAsTable("silver.dq_run_history_operational")

assert spark.table("silver.dq_summary_operational").agg(F.sum("ViolationCount")).first()[0] == exceptions.count()
print(f"DQ run {run_id}: {run.first().StageRows} staged rows, {exceptions.count()} violations")
display(summary.orderBy("Dataset", "RuleID"))
