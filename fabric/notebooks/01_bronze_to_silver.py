# NorthStar Retail | Fabric PySpark notebook source
# Attach lh_northstar as the default Lakehouse before running.
# Bronze tables are produced by pl_ingest_northstar. This notebook writes only
# to the silver schema; it does not alter the existing validated gold tables.

from functools import reduce
from pyspark.sql import functions as F
from pyspark.sql.window import Window

spark.sql("CREATE SCHEMA IF NOT EXISTS silver")

SOURCES = {
    "customer": ("bronze.customers_raw", "CustomerID", "slv_customer"),
    "sales": ("bronze.sales_raw", "SalesLineID", "slv_sales"),
    "inventory": ("bronze.inventory_live_raw", "InventoryKey", "slv_inventory"),
    "purchase_order": ("bronze.supplier_purchase_orders_raw", "PurchaseOrderID", "slv_purchase_order"),
    "shipment": ("bronze.shipments_raw", "ShipmentID", "slv_shipment"),
}

REQUIRED_COLUMNS = {
    "customer": {"CustomerID", "JoinDate", "MarketingConsent"},
    "sales": {"SalesLineID", "OrderDate", "ProductID", "StoreID", "Quantity", "NetSalesINR", "SourceModifiedUTC"},
    "inventory": {"InventoryKey", "SnapshotUTC", "OnHandQty", "ReservedQty", "UnitCostINR", "ModifiedUTC"},
    "purchase_order": {"PurchaseOrderID", "OrderDate", "ExpectedDate", "ReceivedDate", "OrderQty", "ReceivedQty", "ModifiedUTC"},
    "shipment": {"ShipmentID", "ShipDate", "PromisedDate", "DeliveredDate", "ShipmentStatus", "ModifiedUTC"},
}


def read_bronze(name):
    table = SOURCES[name][0]
    if not spark.catalog.tableExists(table):
        raise RuntimeError(f"Missing Bronze table {table}. Run and verify ingestion first.")
    df = spark.table(table)
    missing = REQUIRED_COLUMNS[name] - set(df.columns)
    if missing:
        raise RuntimeError(f"Bronze table {table} is missing columns: {sorted(missing)}")
    if df.isEmpty():
        raise RuntimeError(f"Bronze table {table} has no rows.")
    return df


def clean_strings(df):
    for field in df.schema.fields:
        if field.dataType.simpleString() == "string":
            value = F.trim(F.col(field.name))
            df = df.withColumn(field.name, F.when(value == "", None).otherwise(value))
    return df


def latest_per_key(df, key, timestamp):
    # The stable secondary sort makes a repeated run choose the same row.
    order = [F.col(timestamp).desc_nulls_last()] if timestamp in df.columns else []
    order += [F.sha2(F.to_json(F.struct(*[F.col(c) for c in sorted(df.columns)])), 256).desc()]
    w = Window.partitionBy(key).orderBy(*order)
    return df.withColumn("_rank", F.row_number().over(w)).filter("_rank = 1").drop("_rank")


def date_col(name):
    return F.coalesce(F.to_date(name, "yyyy-MM-dd"), F.to_date(name, "dd-MM-yyyy"))


def utc_col(name):
    return F.coalesce(F.to_timestamp(name, "yyyy-MM-dd'T'HH:mm:ssX"), F.col(name).cast("timestamp"))


def quality(df, name, checks):
    # checks is a list of (rule, invalid predicate, severity).
    failure_arrays = [F.when(predicate, F.array(F.lit(rule))).otherwise(F.array().cast("array<string>"))
                      for rule, predicate, _ in checks]
    failures = reduce(lambda a, b: F.concat(a, b), failure_arrays)
    tagged = df.withColumn("_dq_rules", failures)
    rejected = tagged.filter(F.size("_dq_rules") > 0)
    accepted = tagged.filter(F.size("_dq_rules") == 0).drop("_dq_rules")
    exceptions = (rejected.select(F.lit(name).alias("Dataset"),
                                  F.explode("_dq_rules").alias("RuleID"),
                                  F.to_json(F.struct(*[F.col(c) for c in df.columns])).alias("RecordJSON"))
                  .withColumn("ObservedUTC", F.current_timestamp()))
    return accepted, rejected, exceptions


customers = clean_strings(read_bronze("customer"))
customers = latest_per_key(customers, "CustomerID", "ModifiedUTC")
customers = (customers.withColumn("JoinDate", date_col("JoinDate"))
             .withColumn("MarketingConsent", F.col("MarketingConsent").cast("boolean")))
customers, rejected_customer, dq_customer = quality(customers, "customer", [
    ("CUSTOMER_ID_MISSING", F.col("CustomerID").isNull(), "high"),
    ("JOIN_DATE_INVALID", F.col("JoinDate").isNull(), "medium"),
])

sales = None
dq_sales = None
if spark.catalog.tableExists(SOURCES["sales"][0]):
    sales = clean_strings(read_bronze("sales"))
    sales = latest_per_key(sales, "SalesLineID", "SourceModifiedUTC")
    sales = (sales.withColumn("OrderDate", date_col("OrderDate"))
             .withColumn("Channel", F.initcap(F.col("Channel")))
             .withColumn("Quantity", F.col("Quantity").cast("int"))
             .withColumn("NetSalesINR", F.col("NetSalesINR").cast("decimal(18,2)"))
             .withColumn("SourceModifiedUTC", utc_col("SourceModifiedUTC")))
    sales = sales.withColumn("IsReturn", F.col("Quantity") < 0)
    sales, rejected_sales, dq_sales = quality(sales, "sales", [
        ("SALES_LINE_ID_MISSING", F.col("SalesLineID").isNull(), "high"),
        ("ORDER_DATE_INVALID", F.col("OrderDate").isNull(), "high"),
        ("ZERO_OR_MISSING_QUANTITY", F.col("Quantity").isNull() | (F.col("Quantity") == 0), "high"),
        ("PRODUCT_ID_MISSING", F.col("ProductID").isNull(), "high"),
        ("STORE_ID_MISSING", F.col("StoreID").isNull(), "high"),
    ])

inventory = clean_strings(read_bronze("inventory"))
inventory = latest_per_key(inventory, "InventoryKey", "ModifiedUTC")
inventory = (inventory.withColumn("OnHandQty", F.col("OnHandQty").cast("int"))
             .withColumn("ReservedQty", F.col("ReservedQty").cast("int"))
             .withColumn("AvailableQty", F.col("OnHandQty") - F.col("ReservedQty"))
             .withColumn("SnapshotDate", F.to_date(utc_col("SnapshotUTC")))
             .withColumn("AvailableStockValueINR", F.col("AvailableQty") * F.col("UnitCostINR")))
inventory, rejected_inventory, dq_inventory = quality(inventory, "inventory", [
    ("NEGATIVE_ON_HAND", F.col("OnHandQty") < 0, "critical"),
    ("RESERVED_EXCEEDS_ON_HAND", F.col("ReservedQty") > F.col("OnHandQty"), "high"),
    ("SNAPSHOT_DATE_INVALID", F.col("SnapshotDate").isNull(), "high"),
])

purchase_orders = clean_strings(read_bronze("purchase_order"))
purchase_orders = latest_per_key(purchase_orders, "PurchaseOrderID", "ModifiedUTC")
for c in ("OrderDate", "ExpectedDate", "ReceivedDate"):
    purchase_orders = purchase_orders.withColumn(c, date_col(c))
purchase_orders = (purchase_orders.withColumn("OrderQty", F.col("OrderQty").cast("int"))
                   .withColumn("ReceivedQty", F.col("ReceivedQty").cast("int"))
                   .withColumn("OutstandingQty", F.greatest(F.col("OrderQty") - F.col("ReceivedQty"), F.lit(0)))
                   .withColumn("ReceiptLeadTimeDays", F.datediff("ReceivedDate", "OrderDate"))
                   .withColumn("OnTimeReceiptFlag", (F.col("ReceivedDate") <= F.col("ExpectedDate")).cast("int")))
purchase_orders, rejected_po, dq_po = quality(purchase_orders, "purchase_order", [
    ("PO_ID_MISSING", F.col("PurchaseOrderID").isNull(), "high"),
    ("ORDER_QTY_INVALID", F.col("OrderQty") <= 0, "high"),
    ("RECEIVED_EXCEEDS_ORDER", F.col("ReceivedQty") > F.col("OrderQty"), "medium"),
    ("ORDER_DATE_INVALID", F.col("OrderDate").isNull(), "high"),
])

shipments = clean_strings(read_bronze("shipment"))
shipments = latest_per_key(shipments, "ShipmentID", "ModifiedUTC")
for c in ("ShipDate", "PromisedDate", "DeliveredDate"):
    shipments = shipments.withColumn(c, date_col(c))
shipments = (shipments.withColumn("TransitDays", F.datediff("DeliveredDate", "ShipDate"))
             .withColumn("OnTimeDeliveryFlag", (F.col("DeliveredDate") <= F.col("PromisedDate")).cast("int")))
shipments, rejected_shipment, dq_shipment = quality(shipments, "shipment", [
    ("SHIPMENT_ID_MISSING", F.col("ShipmentID").isNull(), "high"),
    ("PROMISE_BEFORE_SHIP", F.col("PromisedDate") < F.col("ShipDate"), "high"),
    ("DELIVERED_DATE_MISSING", (F.lower(F.col("ShipmentStatus")) == "delivered") & F.col("DeliveredDate").isNull(), "high"),
])

outputs = {
    "slv_customer": customers,
    "slv_inventory": inventory,
    "slv_purchase_order": purchase_orders,
    "slv_shipment": shipments,
}
if sales is not None:
    outputs["slv_sales"] = sales
for target, df in outputs.items():
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"silver.{target}")

exception_frames = [dq_customer, dq_inventory, dq_po, dq_shipment]
if dq_sales is not None:
    exception_frames.append(dq_sales)
exceptions = reduce(lambda a, b: a.unionByName(b), exception_frames)
exceptions.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable("silver.dq_exceptions")

summary_rows = []
for name, df in outputs.items():
    source_name = next(source for source, (_, _, target) in SOURCES.items() if target == name)
    source_count = spark.table(SOURCES[source_name][0]).count()
    accepted_count = df.count()
    summary_rows.append((name, source_count, accepted_count, source_count - accepted_count))
summary = spark.createDataFrame(summary_rows, ["Dataset", "BronzeRows", "SilverRows", "RemovedOrRejectedRows"])
summary.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable("silver.dq_reconciliation")
display(summary)
