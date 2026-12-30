# NorthStar Retail: normalize the supplied simulated promotions API payload.
# Attach lh_northstar. Upload the original synthetic promotions.json to
# Files/api/promotions.json before running. This is a static API simulation,
# not a live REST call or an automated refresh.

from pyspark.sql import functions as F

SOURCE = "Files/api/promotions.json"
spark.sql("CREATE SCHEMA IF NOT EXISTS bronze")
spark.sql("CREATE SCHEMA IF NOT EXISTS silver")
spark.sql("CREATE SCHEMA IF NOT EXISTS gold")

raw = spark.read.option("multiLine", "true").json(SOURCE)
required = {
    "promotionCode", "promotionName", "startDate", "endDate",
    "discountPct", "channel", "region", "active",
}
missing = required - set(raw.columns)
assert not missing, f"Promotion payload lacks fields: {sorted(missing)}"
assert raw.count() == 48, "Expected 48 supplied promotions; review source version"

normalized = (raw
    .select(
        F.upper(F.trim("promotionCode")).alias("PromotionCode"),
        F.trim("promotionName").alias("PromotionName"),
        F.to_date("startDate").alias("StartDate"),
        F.to_date("endDate").alias("EndDate"),
        F.col("discountPct").cast("decimal(9,4)").alias("DiscountPct"),
        F.trim("channel").alias("Channel"),
        F.trim("region").alias("Region"),
        F.col("active").cast("boolean").alias("IsActive"),
    ))

invalid = normalized.filter(
    F.col("PromotionCode").isNull()
    | (F.col("PromotionCode") == "")
    | F.col("StartDate").isNull()
    | F.col("EndDate").isNull()
    | (F.col("EndDate") < F.col("StartDate"))
    | F.col("DiscountPct").isNull()
    | (F.col("DiscountPct") < 0)
    | (F.col("DiscountPct") > 1)
    | F.col("Channel").isNull()
    | F.col("Region").isNull()
)
assert invalid.count() == 0, "Promotion payload contains invalid reference rows"
assert normalized.count() == normalized.select("PromotionCode").distinct().count(), \
    "Promotion codes are not unique"

# Check the fact's nonblank promotion codes before publishing the dimension.
sales_codes = (spark.table("gold.fact_sales")
    .select(F.upper(F.trim("PromotionCode")).alias("PromotionCode"))
    .filter(F.col("PromotionCode").isNotNull() & (F.col("PromotionCode") != ""))
    .distinct())
unmatched = sales_codes.join(normalized.select("PromotionCode"), "PromotionCode", "left_anti")
assert unmatched.count() == 0, "Sales contain promotion codes absent from payload"

# Publish only after all checks pass. Repeated runs replace the same reference
# snapshot; no synthetic sales facts or existing model measures are modified.
raw.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("bronze.promotions_api_raw")
normalized.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("silver.promotions")
normalized.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("gold.dim_promotion")
print(f"Published {normalized.count()} promotions; {sales_codes.count()} fact codes mapped")
