# NorthStar Retail: stage operational Gold tables from reviewed Silver staging.
# Attach lh_northstar. This notebook does not replace model-serving Gold tables.
# Existing dimension key maps are used until Excel master-data ingestion is repaired.

from pyspark.sql import functions as F

spark.sql("CREATE SCHEMA IF NOT EXISTS gold")


def ymd(column):
    return F.date_format(F.col(column), "yyyyMMdd").cast("int")


def dimension(name, natural_key, surrogate_key):
    df = spark.table(f"gold.{name}").select(natural_key, surrogate_key)
    assert df.filter(F.col(natural_key).isNull()).count() == 0, f"{name}: missing natural key"
    assert df.count() == df.select(natural_key).distinct().count(), f"{name}: duplicate natural key"
    return df


products = dimension("dim_product", "ProductID", "ProductKey")
stores = dimension("dim_store", "StoreID", "StoreKey")
suppliers = dimension("dim_supplier", "SupplierName", "SupplierKey")
supplier_lookup = suppliers.withColumn("_SupplierJoin", F.lower(F.trim("SupplierName"))).drop("SupplierName")
assert supplier_lookup.count() == supplier_lookup.select("_SupplierJoin").distinct().count(), "Supplier names collide after normalization"
customers = dimension("dim_customer", "CustomerID", "CustomerKey")
dates = spark.table("gold.dim_date").select("DateKey").distinct()

silver_customer = spark.table("silver.stage_customers")
silver_inventory = spark.table("silver.stage_inventory")
silver_po = spark.table("silver.stage_supplier_purchase_orders")
silver_shipment = spark.table("silver.stage_shipments")

candidate = {
    "dim_customer": silver_customer.join(customers, "CustomerID", "left"),
    "fact_inventory_snapshot": (silver_inventory
        .join(products, "ProductID", "left")
        .join(stores, "StoreID", "left")
        .withColumn("SnapshotDateKey", ymd("SnapshotUTC"))),
    "fact_purchase_orders": (silver_po
        .join(products, "ProductID", "left")
        .join(stores, "StoreID", "left")
        .withColumn("_SupplierJoin", F.lower(F.trim("SupplierName")))
        .join(supplier_lookup, "_SupplierJoin", "left")
        .drop("_SupplierJoin")
        .withColumn("OrderDateKey", ymd("OrderDate"))
        .withColumn("ExpectedDateKey", ymd("ExpectedDate"))
        .withColumn("ReceivedDateKey", ymd("ReceivedDate"))
        .withColumn("POStatus", F.upper("POStatus"))),
    # Preserve the current model's carrier label during this exact replay.
    "fact_shipments": (silver_shipment
        .withColumn("_SupplierJoin", F.lower(F.trim("SupplierName")))
        .join(supplier_lookup, "_SupplierJoin", "left")
        .drop("_SupplierJoin")
        .withColumn("ShipDateKey", ymd("ShipDate"))
        .withColumn("PromisedDateKey", ymd("PromisedDate"))
        .withColumn("DeliveredDateKey", ymd("DeliveredDate"))
        .withColumn("Carrier", F.when(F.lower("Carrier") == "dhl", "Dhl").otherwise(F.col("Carrier")))),
}

business_key = {
    "dim_customer": "CustomerID",
    "fact_inventory_snapshot": "InventoryKey",
    "fact_purchase_orders": "PurchaseOrderID",
    "fact_shipments": "ShipmentID",
}
source_table = {
    "dim_customer": "silver.stage_customers",
    "fact_inventory_snapshot": "silver.stage_inventory",
    "fact_purchase_orders": "silver.stage_supplier_purchase_orders",
    "fact_shipments": "silver.stage_shipments",
}
dimension_keys = {
    "dim_customer": ["CustomerKey"],
    "fact_inventory_snapshot": ["ProductKey", "StoreKey", "SnapshotDateKey"],
    "fact_purchase_orders": ["SupplierKey", "ProductKey", "StoreKey", "OrderDateKey"],
    "fact_shipments": ["SupplierKey", "ShipDateKey"],
}
date_keys = {
    "dim_customer": [],
    "fact_inventory_snapshot": ["SnapshotDateKey"],
    "fact_purchase_orders": ["OrderDateKey", "ExpectedDateKey", "ReceivedDateKey"],
    "fact_shipments": ["ShipDateKey", "PromisedDateKey", "DeliveredDateKey"],
}
control_columns = {
    "dim_customer": [],
    "fact_inventory_snapshot": ["OnHandQty", "ReservedQty", "AvailableQty", "AvailableStockValueINR"],
    "fact_purchase_orders": ["OrderQty", "ReceivedQty", "OutstandingQty", "OrderedValueINR", "ReceivedValueINR"],
    "fact_shipments": ["FreightCostINR", "ReturnFlag", "OnTimeDeliveryFlag"],
}


def match_model_schema(name, df):
    current = spark.table(f"gold.{name}")
    missing = set(current.columns) - set(df.columns)
    assert not missing, f"gold.{name}: missing staged columns {sorted(missing)}"
    return df.select(*[
        F.col(field.name).cast(field.dataType).alias(field.name)
        for field in current.schema.fields
    ])


results = []
controls = []
for name, raw_candidate in candidate.items():
    staged = match_model_schema(name, raw_candidate)
    current = spark.table(f"gold.{name}").select(*staged.columns)
    key = business_key[name]
    source_count = spark.table(source_table[name]).count()
    staged_count = staged.count()
    current_count = current.count()
    duplicate_keys = staged_count - staged.select(key).distinct().count()
    missing_keys = staged.filter(F.col(key).isNull()).count()
    missing_dimension_keys = sum(staged.filter(F.col(k).isNull()).count() for k in dimension_keys[name])
    assert source_count == staged_count, f"{name}: source-to-stage row count changed"
    assert duplicate_keys == 0 and missing_keys == 0, f"{name}: business key failure"
    assert missing_dimension_keys == 0, f"{name}: unmatched required dimension keys"
    for date_key in date_keys[name]:
        used_dates = staged.filter(F.col(date_key).isNotNull()).select(date_key).distinct()
        assert used_dates.join(dates, used_dates[date_key] == dates["DateKey"], "left_anti").count() == 0, \
            f"{name}: {date_key} absent from date dimension"
    for control in control_columns[name]:
        stage_total = staged.agg(F.sum(F.col(control).cast("decimal(28,2)"))).first()[0]
        current_total = current.agg(F.sum(F.col(control).cast("decimal(28,2)"))).first()[0]
        controls.append((name, control, str(stage_total), str(current_total)))
    staged.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
        .saveAsTable(f"gold.stage_{name}")
    # exceptAll checks both unexpected and missing rows, including duplicates.
    new_rows = staged.exceptAll(current).count()
    old_rows = current.exceptAll(staged).count()
    results.append((name, source_count, staged_count, current_count, new_rows, old_rows))

comparison = spark.createDataFrame(results, [
    "GoldTable", "SilverStageRows", "GoldStageRows", "CurrentGoldRows",
    "RowsOnlyInStage", "RowsOnlyInCurrent",
]).withColumn("CheckedUTC", F.current_timestamp())
comparison.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("gold.dq_operational_stage_comparison")
control_comparison = spark.createDataFrame(controls, [
    "GoldTable", "ControlColumn", "StageTotal", "CurrentTotal",
]).withColumn("CheckedUTC", F.current_timestamp())
control_comparison.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("gold.dq_operational_control_comparison")
display(comparison.orderBy("GoldTable"))
display(control_comparison.orderBy("GoldTable", "ControlColumn"))
print("Gold stage comparison complete; model-serving tables were not replaced")
