#!/usr/bin/env python
# coding: utf-8

# ## nb_northstar_lakehouse_audit
#
# New notebook

# In[1]:


from pyspark.sql import functions as F
from datetime import datetime

# NorthStar Lakehouse audit: inspect every existing medallion table without changing it.
expected = {
    "bronze": ["customers_raw", "inventory_live_raw", "shipments_raw", "supplier_purchase_orders_raw"],
    "silver": ["customers", "inventory", "shipments", "supplier_purchase_orders"],
    "gold": ["dim_customer", "dim_date", "dim_product", "dim_store", "dim_supplier",
             "fact_inventory_snapshot", "fact_purchase_orders", "fact_shipments"],
}
results = []
for layer, tables in expected.items():
    for table in tables:
        name = f"{layer}.{table}"
        try:
            df = spark.table(name)
            count = df.count()
            results.append((layer, table, "OK", count, len(df.columns), ", ".join(df.columns)))
        except Exception as exc:
            results.append((layer, table, "ERROR", None, None, str(exc)[:300]))

audit = spark.createDataFrame(results, ["layer", "table", "status", "row_count", "column_count", "details"])
display(audit.orderBy("layer", "table"))
print(f"Audit time UTC: {datetime.utcnow().isoformat()}Z")
print(f"Available tables: {sum(r[2] == 'OK' for r in results)}/{len(results)}")


# In[2]:


from pyspark.sql import functions as F

# Key-level checks and Bronze-to-Silver reconciliation for operational sources.
checks = [
    ("customers_raw", "customers", "CustomerID"),
    ("inventory_live_raw", "inventory", "InventoryKey"),
    ("shipments_raw", "shipments", "ShipmentID"),
    ("supplier_purchase_orders_raw", "supplier_purchase_orders", "PurchaseOrderID"),
]
quality_rows = []
for raw_name, clean_name, key in checks:
    raw = spark.table(f"bronze.{raw_name}")
    clean = spark.table(f"silver.{clean_name}")
    raw_count = raw.count()
    clean_count = clean.count()
    null_keys = clean.filter(F.col(key).isNull() | (F.trim(F.col(key).cast("string")) == "")).count()
    duplicate_keys = clean_count - clean.select(key).distinct().count()
    status = "PASS" if raw_count == clean_count and null_keys == 0 and duplicate_keys == 0 else "REVIEW"
    quality_rows.append((clean_name, raw_count, clean_count, null_keys, duplicate_keys, status))
quality_audit = spark.createDataFrame(quality_rows,
    ["dataset", "bronze_rows", "silver_rows", "silver_null_keys", "silver_duplicate_keys", "status"])
display(quality_audit)
print("Validation passed:", all(r[-1] == "PASS" for r in quality_rows))


# In[4]:


from pyspark.sql import functions as F

# Validate conformed Gold keys used by the Direct Lake model.
links = [
    ("fact_inventory_snapshot", "ProductKey", "dim_product", "ProductKey"),
    ("fact_inventory_snapshot", "StoreKey", "dim_store", "StoreKey"),
    ("fact_inventory_snapshot", "SnapshotDateKey", "dim_date", "DateKey"),
    ("fact_purchase_orders", "SupplierKey", "dim_supplier", "SupplierKey"),
    ("fact_purchase_orders", "ProductKey", "dim_product", "ProductKey"),
    ("fact_purchase_orders", "StoreKey", "dim_store", "StoreKey"),
    ("fact_purchase_orders", "OrderDateKey", "dim_date", "DateKey"),
    ("fact_shipments", "SupplierKey", "dim_supplier", "SupplierKey"),
    ("fact_shipments", "ShipDateKey", "dim_date", "DateKey"),
]
model_rows = []
for fact_name, fact_key, dim_name, dim_key in links:
    fact = spark.table(f"gold.{fact_name}").select(fact_key)
    dim = spark.table(f"gold.{dim_name}").select(F.col(dim_key).alias(fact_key)).distinct()
    missing = fact.filter(F.col(fact_key).isNull()).count()
    orphan = fact.filter(F.col(fact_key).isNotNull()).join(dim, fact_key, "left_anti").count()
    model_rows.append((fact_name, fact_key, dim_name, missing, orphan,
                       "PASS" if missing == 0 and orphan == 0 else "REVIEW"))
model_audit = spark.createDataFrame(model_rows,
    ["fact", "key", "dimension", "null_keys", "orphan_keys", "status"])
display(model_audit)
print("Gold key validation passed:", all(r[-1] == "PASS" for r in model_rows))


# In[5]:


from pyspark.sql import functions as F

dates = spark.table("gold.dim_date")
shipments = spark.table("gold.fact_shipments")
print("Calendar range and shipment key range:")
display(dates.agg(F.min("DateKey").alias("dim_min"), F.max("DateKey").alias("dim_max"), F.count("*").alias("dim_rows")))
display(shipments.agg(F.min("ShipDateKey").alias("ship_min"), F.max("ShipDateKey").alias("ship_max"), F.count("*").alias("shipment_rows")))
missing_dates = (shipments.select("ShipDateKey")
    .join(dates.select(F.col("DateKey").alias("ShipDateKey")), "ShipDateKey", "left_anti")
    .groupBy("ShipDateKey").count().orderBy(F.desc("count")))
display(missing_dates.limit(20))


# In[6]:


dates = spark.table("gold.dim_date")
print("Date dimension schema:", dates.dtypes)
display(dates.orderBy("CalendarDate").limit(3))


# In[7]:


from datetime import datetime, timedelta
from pyspark.sql import functions as F

# Idempotent repair: extend the calendar backward to the earliest shipment date.
calendar = spark.table("gold.dim_date")
ship_min_key = spark.table("gold.fact_shipments").agg(F.min("ShipDateKey")).first()[0]
start = datetime.strptime(str(ship_min_key), "%Y%m%d").date()
end = calendar.agg(F.min("CalendarDate")).first()[0] - timedelta(days=1)
if start <= end:
    days = spark.sql(f"SELECT explode(sequence(to_date('{start}'), to_date('{end}'), interval 1 day)) AS CalendarDate")
    extension = days.select(
        F.date_format("CalendarDate", "yyyyMMdd").cast("int").alias("DateKey"),
        F.col("CalendarDate"),
        F.year("CalendarDate").alias("Year"),
        F.quarter("CalendarDate").alias("Quarter"),
        F.month("CalendarDate").alias("MonthNumber"),
        F.date_format("CalendarDate", "MMMM").alias("MonthName"),
        F.weekofyear("CalendarDate").alias("WeekOfYear"),
        F.dayofmonth("CalendarDate").alias("DayOfMonth"),
        F.date_format("CalendarDate", "EEEE").alias("DayName"),
        F.dayofweek("CalendarDate").isin(1, 7).alias("IsWeekend"),
    )
    missing = extension.join(calendar.select("DateKey"), "DateKey", "left_anti")
    appended = missing.count()
    if appended:
        missing.select(*calendar.columns).write.format("delta").mode("append").saveAsTable("gold.dim_date")
    print("Calendar rows appended:", appended)
else:
    print("Calendar already covers the earliest shipment date")


# In[8]:


from pyspark.sql import functions as F

calendar = spark.table("gold.dim_date")
ships = spark.table("gold.fact_shipments")
orphan_ship_dates = ships.select("ShipDateKey").join(
    calendar.select(F.col("DateKey").alias("ShipDateKey")), "ShipDateKey", "left_anti").count()
duplicate_calendar_keys = calendar.count() - calendar.select("DateKey").distinct().count()
print("Date dimension rows:", calendar.count())
print("Shipment date orphans after repair:", orphan_ship_dates)
print("Duplicate calendar keys:", duplicate_calendar_keys)
assert orphan_ship_dates == 0 and duplicate_calendar_keys == 0, "Calendar repair failed validation"
print("Calendar repair validation: PASS")
