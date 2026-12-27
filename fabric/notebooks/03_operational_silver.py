# NorthStar Retail: reproducible operational Bronze -> Silver preparation.
# Attach lh_northstar as the default Lakehouse. Run in Fabric Spark.
# This script stages clean tables and quality evidence. It never replaces the
# report-serving silver or gold tables automatically.

from functools import reduce
from pyspark.sql import functions as F
from pyspark.sql.window import Window

spark.sql("CREATE SCHEMA IF NOT EXISTS silver")

SOURCES = {
    "customers": ("bronze.customers_raw", "CustomerID"),
    "inventory": ("bronze.inventory_live_raw", "InventoryKey"),
    "supplier_purchase_orders": ("bronze.supplier_purchase_orders_raw", "PurchaseOrderID"),
    "shipments": ("bronze.shipments_raw", "ShipmentID"),
}

REQUIRED = {
    "customers": {"CustomerID", "CustomerSegment", "City", "State", "Region", "JoinDate", "LoyaltyTier", "MarketingConsent"},
    "inventory": {"InventoryKey", "SnapshotUTC", "ProductID", "StoreID", "OnHandQty", "ReservedQty", "ReorderPoint", "LeadTimeDays", "LastReceiptDate", "UnitCostINR", "ModifiedUTC"},
    "supplier_purchase_orders": {"PurchaseOrderID", "SupplierName", "ProductID", "StoreID", "OrderDate", "ExpectedDate", "ReceivedDate", "OrderQty", "ReceivedQty", "UnitCostINR", "POStatus", "ModifiedUTC"},
    "shipments": {"ShipmentID", "OrderID", "SupplierName", "ShipDate", "PromisedDate", "DeliveredDate", "Carrier", "ShipmentStatus", "FreightCostINR", "ReturnFlag", "ReturnReason", "ModifiedUTC"},
}


def source(name):
    table = SOURCES[name][0]
    if not spark.catalog.tableExists(table):
        raise RuntimeError(f"Required Bronze table is absent: {table}")
    df = spark.table(table)
    missing = REQUIRED[name] - set(df.columns)
    if missing:
        raise RuntimeError(f"{table} lacks columns: {sorted(missing)}")
    if df.isEmpty():
        raise RuntimeError(f"{table} is empty")
    for field in df.schema.fields:
        if field.dataType.simpleString() == "string":
            value = F.trim(F.col(field.name))
            df = df.withColumn(field.name, F.when(value == "", None).otherwise(value))
    return df


def latest(df, key):
    fingerprint = F.sha2(F.to_json(F.struct(*[F.col(c) for c in sorted(df.columns)])), 256)
    order = []
    if "ModifiedUTC" in df.columns:
        order.append(F.to_timestamp("ModifiedUTC").desc_nulls_last())
    order.append(fingerprint.desc())
    rank = Window.partitionBy(key).orderBy(*order)
    ranked = df.withColumn("_dq_rank", F.row_number().over(rank))
    return ranked.filter("_dq_rank = 1").drop("_dq_rank"), ranked.filter("_dq_rank > 1").drop("_dq_rank")


def as_date(name):
    # Blob customer CSV dates are dd-MM-yyyy; SQL sources are ISO dates.
    value = F.col(name)
    return F.coalesce(
        F.to_date(value, "yyyy-MM-dd"),
        F.to_date(value, "dd-MM-yyyy"),
    )


def as_timestamp(name):
    return F.to_timestamp(name)


def exceptions(df, dataset, rules):
    # One row per violated rule. Warning rules are retained in Silver.
    frames = []
    for rule_id, severity, predicate in rules:
        frames.append(df.filter(predicate).select(
            F.lit(dataset).alias("Dataset"),
            F.lit(rule_id).alias("RuleID"),
            F.lit(severity).alias("Severity"),
            F.to_json(F.struct(*[F.col(c) for c in df.columns])).alias("RecordJSON"),
            F.current_timestamp().alias("ObservedUTC"),
        ))
    return reduce(lambda a, b: a.unionByName(b), frames)


customer_raw = source("customers")
customer, customer_duplicates = latest(customer_raw, "CustomerID")
customer = (customer
    .withColumn("JoinDate", as_date("JoinDate"))
    .withColumn("MarketingConsent", F.col("MarketingConsent").cast("boolean"))
    .withColumn("SilverLoadedUTC", F.current_timestamp()))

inventory_raw = source("inventory")
inventory, inventory_duplicates = latest(inventory_raw, "InventoryKey")
inventory = (inventory
    .withColumn("SnapshotUTC", as_timestamp("SnapshotUTC"))
    .withColumn("ModifiedUTC", as_timestamp("ModifiedUTC"))
    .withColumn("LastReceiptDate", as_date("LastReceiptDate"))
    .withColumn("OnHandQty", F.col("OnHandQty").cast("int"))
    .withColumn("ReservedQty", F.col("ReservedQty").cast("int"))
    .withColumn("ReorderPoint", F.col("ReorderPoint").cast("int"))
    .withColumn("LeadTimeDays", F.col("LeadTimeDays").cast("int"))
    .withColumn("UnitCostINR", F.col("UnitCostINR").cast("decimal(18,2)"))
    .withColumn("AvailableQty", F.col("OnHandQty") - F.col("ReservedQty"))
    .withColumn("AvailableStockValueINR", F.col("AvailableQty") * F.col("UnitCostINR"))
    .withColumn("InventoryStatus", F.when(F.col("AvailableQty") <= 0, "Stockout")
        .when(F.col("AvailableQty") <= F.col("ReorderPoint"), "Reorder")
        .otherwise("Healthy"))
    .withColumn("SilverLoadedUTC", F.current_timestamp()))

po_raw = source("supplier_purchase_orders")
po, po_duplicates = latest(po_raw, "PurchaseOrderID")
po = (po
    .withColumn("OrderDate", as_date("OrderDate"))
    .withColumn("ExpectedDate", as_date("ExpectedDate"))
    .withColumn("ReceivedDate", as_date("ReceivedDate"))
    .withColumn("ModifiedUTC", as_timestamp("ModifiedUTC"))
    .withColumn("OrderQty", F.col("OrderQty").cast("int"))
    .withColumn("ReceivedQty", F.col("ReceivedQty").cast("int"))
    .withColumn("UnitCostINR", F.col("UnitCostINR").cast("decimal(18,2)"))
    .withColumn("OutstandingQty", F.greatest(F.col("OrderQty") - F.col("ReceivedQty"), F.lit(0)))
    .withColumn("OrderedValueINR", F.col("OrderQty") * F.col("UnitCostINR"))
    .withColumn("ReceivedValueINR", F.col("ReceivedQty") * F.col("UnitCostINR"))
    .withColumn("OnTimeReceiptFlag", (F.col("ReceivedDate") <= F.col("ExpectedDate")).cast("int"))
    .withColumn("ReceiptLeadTimeDays", F.datediff("ReceivedDate", "OrderDate"))
    .withColumn("SilverLoadedUTC", F.current_timestamp()))

shipment_raw = source("shipments")
shipment, shipment_duplicates = latest(shipment_raw, "ShipmentID")
shipment = (shipment
    .withColumn("ShipDate", as_date("ShipDate"))
    .withColumn("PromisedDate", as_date("PromisedDate"))
    .withColumn("DeliveredDate", as_date("DeliveredDate"))
    .withColumn("ModifiedUTC", as_timestamp("ModifiedUTC"))
    .withColumn("FreightCostINR", F.col("FreightCostINR").cast("decimal(18,2)"))
    .withColumn("ReturnFlag", F.col("ReturnFlag").cast("boolean"))
    .withColumn("OnTimeDeliveryFlag", (F.col("DeliveredDate") <= F.col("PromisedDate")).cast("int"))
    .withColumn("TransitDays", F.datediff("DeliveredDate", "ShipDate"))
    .withColumn("SilverLoadedUTC", F.current_timestamp()))

prepared = {
    "customers": (customer_raw, customer, customer_duplicates, "CustomerID"),
    "inventory": (inventory_raw, inventory, inventory_duplicates, "InventoryKey"),
    "supplier_purchase_orders": (po_raw, po, po_duplicates, "PurchaseOrderID"),
    "shipments": (shipment_raw, shipment, shipment_duplicates, "ShipmentID"),
}

quality = [
    exceptions(customer, "customers", [
        ("CUSTOMER_ID_MISSING", "critical", F.col("CustomerID").isNull()),
        ("JOIN_DATE_INVALID", "high", F.col("JoinDate").isNull()),
        ("STATE_MISSING", "medium", F.col("State").isNull()),
    ]),
    exceptions(inventory, "inventory", [
        ("INVENTORY_KEY_MISSING", "critical", F.col("InventoryKey").isNull()),
        ("NEGATIVE_ON_HAND", "high", F.col("OnHandQty") < 0),
        ("RESERVED_EXCEEDS_ON_HAND", "high", F.col("ReservedQty") > F.col("OnHandQty")),
        ("SNAPSHOT_INVALID", "critical", F.col("SnapshotUTC").isNull()),
    ]),
    exceptions(po, "supplier_purchase_orders", [
        ("PO_ID_MISSING", "critical", F.col("PurchaseOrderID").isNull()),
        ("ORDER_QTY_INVALID", "high", F.col("OrderQty") <= 0),
        ("RECEIVED_EXCEEDS_ORDER", "high", F.col("ReceivedQty") > F.col("OrderQty")),
        ("ORDER_DATE_INVALID", "critical", F.col("OrderDate").isNull()),
    ]),
    exceptions(shipment, "shipments", [
        ("SHIPMENT_ID_MISSING", "critical", F.col("ShipmentID").isNull()),
        ("PROMISE_BEFORE_SHIP", "high", F.col("PromisedDate") < F.col("ShipDate")),
        ("DELIVERED_DATE_MISSING", "high", (F.lower("ShipmentStatus") == "delivered") & F.col("DeliveredDate").isNull()),
        ("NEGATIVE_TRANSIT", "high", F.col("TransitDays") < 0),
    ]),
]
for name, (_, _, dup, _) in prepared.items():
    quality.append(exceptions(dup, name, [("DUPLICATE_BUSINESS_KEY", "high", F.lit(True))]))
dq = reduce(lambda a, b: a.unionByName(b), quality)

rows = []
for name, (raw, clean, dup, key) in prepared.items():
    bronze_rows, silver_rows, duplicate_rows = raw.count(), clean.count(), dup.count()
    null_keys = clean.filter(F.col(key).isNull()).count()
    assert bronze_rows == silver_rows + duplicate_rows, f"{name}: row reconciliation failed"
    assert null_keys == 0, f"{name}: null business keys require quarantine"
    assert silver_rows == clean.select(key).distinct().count(), f"{name}: key is not unique"
    existing = f"silver.{name}"
    assert spark.catalog.tableExists(existing), f"{existing} is absent; inspect before publishing"
    existing_df = spark.table(existing)
    assert set(existing_df.columns) == set(clean.columns), f"{existing}: schema drift; inspect stage"
    rows.append((name, bronze_rows, silver_rows, duplicate_rows, existing_df.count()))

reconciliation = spark.createDataFrame(rows, [
    "Dataset", "BronzeRows", "StageRows", "DuplicateRows", "CurrentSilverRows"
])

# Stage only. The promotion step is separate so downstream reports stay stable
# until the staged counts, rules, data types and control totals are reviewed.
for name, (_, clean, _, _) in prepared.items():
    clean.select(*spark.table(f"silver.{name}").columns).write.format("delta") \
        .mode("overwrite").option("overwriteSchema", "true") \
        .saveAsTable(f"silver.stage_{name}")
dq.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("silver.dq_exceptions_operational_stage")
reconciliation.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("silver.dq_reconciliation_operational_stage")
display(reconciliation)
display(dq.groupBy("Dataset", "RuleID", "Severity").count().orderBy("Dataset", "RuleID"))
