# NorthStar sales transformation deployed in nb_northstar_lakehouse_audit.
# Attach lh_northstar as the default Lakehouse before running.
# This notebook section overwrites only silver.sales,
# silver.sales_exceptions, and gold.fact_sales. The Bronze copy remains intact.

from pyspark.sql import functions as F
from pyspark.sql.window import Window

raw_sales = spark.table("bronze.sales_raw")
df = raw_sales
for name in ["SalesLineID", "OrderID", "ProductID", "StoreID", "Channel", "CustomerID", "PromotionCode"]:
    value = F.trim(F.col(name))
    df = df.withColumn(name, F.when(value == "", None).otherwise(value))

df = df.withColumn("Channel", F.initcap("Channel"))
df = df.withColumn("OrderDate", F.to_date("OrderDate"))
df = df.withColumn("SourceModifiedUTC", F.to_timestamp("SourceModifiedUTC"))
df = df.withColumn("Quantity", F.col("Quantity").cast("int"))
for name in ["UnitPriceINR", "DiscountPct", "GrossSalesINR", "NetSalesINR", "TaxAmountINR", "UnitCostINR"]:
    df = df.withColumn(name, F.col(name).cast("decimal(18,2)"))
df = df.withColumn("IsReturn", F.col("Quantity") < 0)

# Choose the latest version of each line. The hash makes timestamp ties stable.
fingerprint = F.sha2(F.to_json(F.struct(*[F.col(c) for c in sorted(df.columns)])), 256)
window = Window.partitionBy("SalesLineID").orderBy(
    F.col("SourceModifiedUTC").desc_nulls_last(), fingerprint.desc()
)
ranked = df.withColumn("_rank", F.row_number().over(window))
duplicates = (
    ranked.filter("_rank > 1").select("SalesLineID")
    .withColumn("Issue", F.lit("DUPLICATE_SALES_LINE_ID"))
)
silver_sales = ranked.filter("_rank = 1").drop("_rank")

invalid = silver_sales.filter(
    F.col("SalesLineID").isNull()
    | F.col("OrderDate").isNull()
    | F.col("ProductID").isNull()
    | F.col("StoreID").isNull()
    | F.col("Quantity").isNull()
    | (F.col("Quantity") == 0)
    | F.col("NetSalesINR").isNull()
)
assert invalid.count() == 0, "Invalid core sales fields require review before writing"

products = spark.table("gold.dim_product").select("ProductID", "ProductKey")
stores = spark.table("gold.dim_store").select("StoreID", "StoreKey")
customers = spark.table("gold.dim_customer").select("CustomerID", "CustomerKey")
dates = spark.table("gold.dim_date").select(F.col("DateKey").alias("OrderDateKey"))

unmapped = (
    silver_sales.select("SalesLineID", "ProductID")
    .join(products.select("ProductID"), "ProductID", "left_anti")
    .select("SalesLineID")
    .withColumn("Issue", F.lit("PRODUCT_NOT_IN_DIMENSION"))
)

fact = (
    silver_sales.join(products, "ProductID", "inner")
    .join(stores, "StoreID", "inner")
    .join(customers, "CustomerID", "left")
    .withColumn("OrderDateKey", F.date_format("OrderDate", "yyyyMMdd").cast("int"))
    .withColumn("MissingCustomerFlag", F.col("CustomerKey").isNull())
    .select(
        "SalesLineID", "OrderID", "OrderDateKey", "ProductKey", "StoreKey",
        "CustomerKey", "Channel", "Quantity", "UnitPriceINR", "DiscountPct",
        "GrossSalesINR", "NetSalesINR", "TaxAmountINR", "UnitCostINR",
        "PromotionCode", "IsReturn", "MissingCustomerFlag", "SourceModifiedUTC",
    )
)

assert fact.select("OrderDateKey").join(dates, "OrderDateKey", "left_anti").count() == 0
raw_count, silver_count, fact_count = raw_sales.count(), silver_sales.count(), fact.count()
duplicate_count, unmapped_count = duplicates.count(), unmapped.count()
assert raw_count == silver_count + duplicate_count, "Bronze to Silver reconciliation failed"
assert silver_count == fact_count + unmapped_count, "Silver to Gold reconciliation failed"
assert fact_count == fact.select("SalesLineID").distinct().count(), "Gold sales key duplicates"

print("Reconciliation:", raw_count, silver_count, fact_count, duplicate_count, unmapped_count)
print("Missing customer keys in Gold:", fact.filter("MissingCustomerFlag").count())
silver_sales.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable("silver.sales")
duplicates.unionByName(unmapped).write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable("silver.sales_exceptions")
fact.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable("gold.fact_sales")
print("Saved silver.sales, silver.sales_exceptions, gold.fact_sales")
