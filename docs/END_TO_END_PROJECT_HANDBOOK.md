# NorthStar Retail Microsoft Fabric Project Handbook

## 1. Document purpose

This handbook records the NorthStar Retail analytics project from source-data creation through Azure, Microsoft Fabric, the semantic model, Power BI reporting, security, validation, operations, and remaining production-hardening work.

The document deliberately distinguishes four states:

- **Implemented and verified**: confirmed in the project files or the live Fabric workspace.
- **Implemented but not source-exported**: present in Fabric, but its full definition is not stored in Git.
- **Designed or recommended**: part of the target architecture, but not deployed.
- **Optional**: supplied for learning or future extension and not used by the final report.

This distinction prevents planned work from being presented as completed work.

### Current status — 26 December 2026

Later live work supersedes several historical counts below. Sales data was uploaded and copied to Bronze (60,000 rows), transformed into Silver (59,972 rows, with 76 exception records) and Gold `fact_sales` (59,924 rows), then added to the Direct Lake model. The model has 9 tables, 17 relationships, and 60 explicit DAX measures. `NorthStar Fabric Report` now has six pages and 49 visuals, including a Sales Performance page. The checked-in PBIP has a matching seven-visual sales page. See `VALIDATION_RESULTS.md` and `PROJECT_COMPLETION.md` for reconciliation and exact limitations. The annual forecast is still unverified, Excel ingestion is blocked by the gateway connection, and production orchestration and governance remain open. F2 was confirmed paused after the 26 December report session.

### Live status update — 23 December 2026

The original notebook placeholder and 1,461-row date dimension described later in this historical handbook are now superseded. The live `nb_northstar_lakehouse_audit` notebook in `NorthStar-Fabric-DEV` ran seven cells successfully against `lh_northstar`. It verified four Bronze, four Silver, and eight Gold tables. All four operational Bronze-to-Silver count and key checks passed. Its Gold audit found 4,915 shipment rows whose 2023 `ShipDateKey` was absent from `dim_date`; 365 calendar dates were appended. A clean rerun passed all checked Gold relationships and reported 1,826 calendar rows, zero orphan ship dates, and zero duplicate calendar keys. The notebook is source-exported in `fabric/notebooks/`.

The pipeline still contains six copy/snapshot activities. `Copy_Blob_Sales_To_Bronze` is deactivated, and the pipeline has no configured schedule. Sales and Excel Bronze tables were not present in the audited Lakehouse. The notebook is a validation and repair artifact; production Silver/Gold transformation, incremental loads, forecast extension, API ingestion, and application/governance work remain open.

## 2. Business case

NorthStar Retail needs one decision-support solution for inventory availability, procurement, supplier performance, shipment execution, freight cost, returns, and forward planning. The source data is distributed across files, cloud databases, Azure Storage, and an on-premises operational database.

The primary business questions are:

1. How much stock is available, reserved, below reorder point, or stocked out?
2. Which suppliers have the highest ordered value, low fill rate, late receipts, or open purchase orders?
3. What is the shipment volume, freight cost, transit time, return rate, and on-time-delivery rate?
4. How are ordered value and operational KPIs changing over time?
5. Which managers should see which supplier, customer, workforce, or salary information?
6. How can the solution be operated at low cost using Fabric F2 and Azure SQL serverless?

## 3. Implemented solution summary

| Layer | Implemented item | Status |
|---|---|---|
| Azure | Resource group `rg-northstar-fabric-dev` | Implemented |
| Azure | Fabric capacity `northstarfabricf2`, F2, Central India | Implemented; manually started and paused for cost control |
| Azure | Storage account `northstarstgdev` and private container `northstar-raw` | Implemented |
| Azure | Azure SQL server `northstar-sql-dev.database.windows.net` and database `northstar-db-dev` | Implemented; serverless |
| Gateway | Standard on-premises data gateway | Implemented |
| Fabric | Workspace `NorthStar-Fabric-DEV` assigned to F2 | Implemented |
| Fabric | Lakehouse `lh_northstar` and SQL analytics endpoint | Implemented |
| Fabric | Pipeline `pl_ingest_northstar` | Implemented with six Bronze activities |
| Fabric | Notebook `Notebook 1` | Item exists; transformation code is not implemented |
| Fabric | Semantic model `NorthStar Gold Semantic Model` | Implemented and validated |
| Power BI | Report `NorthStar Fabric Report` and PBIP package | Implemented |
| Git | Public repository with PBIP and documentation | Implemented; secrets and raw data excluded |

## 4. Solution architecture

```text
Excel workbook             Azure Blob CSV partitions
Azure SQL serverless       On-premises SQL Server through gateway
Optional promotions JSON/OpenAPI
                 |
                 v
Fabric connections and Data Factory pipeline
                 |
                 v
Bronze landing in Lakehouse / OneLake
                 |
                 v
Silver quality and conformance rules
                 |
                 v
Gold Delta tables in schema gold
                 |
                 v
Direct Lake semantic model
                 |
                 v
Power BI report, DAX, RLS, OLS, forecast, PBIP and Git
```

The final semantic model uses **Direct Lake** tables from the Lakehouse Gold layer. Azure SQL and on-premises SQL Server are operational sources for ingestion. They are not DirectQuery partitions in the final validated Gold model.

## 5. Synthetic dataset production

All records are synthetic. They resemble realistic Indian retail operations but do not represent real people or organizations. Currency is INR and geography is India.

### 5.1 Source volumes

| Source | Dataset | Rows |
|---|---|---:|
| Azure Blob | Monthly sales order-line CSV files, 36 year/month partitions | 60,000 |
| Azure Blob | Customers | 15,000 |
| SQL Server | Shipment operations | 15,000 |
| Azure SQL | Live inventory | 7,500 |
| Azure SQL | Supplier purchase orders | 5,000 |
| Excel | Monthly budget | 1,920 |
| Excel | Employee roster | 500 |
| Excel | Products | 250 |
| Excel | Stores | 30 |
| REST/API mock | Promotions | 48 |
| **Total** |  | **105,248** |

### 5.2 Excel workbook

Workbook: `NorthStar_Planning_HR_MasterData.xlsx`

| Sheet | Rows | Purpose |
|---|---:|---|
| Read Me | 11 | Source description and usage notes |
| Monthly Budget | 1,920 | Month, region, store, channel and category budgets |
| Employee Roster | 500 | HR roster, salary and National ID training data |
| Products | 250 | Product master and supplier assignment |
| Stores | 30 | Indian store master and geography |
| Security Map | 16 | User, role, region/store and sensitive-data permissions |
| Checks | 7 | Workbook-level source controls |

Important sensitive columns are `AnnualSalaryINR` and `NationalID`. They were supplied for masking and security practice, but the HR table was not included in the final eight-table Gold semantic model.

### 5.3 Azure Blob files

- `dimensions/customers.csv` contains customer segment, geography, join date, loyalty tier, and marketing consent.
- `sales/year=YYYY/month=MM/*.csv` contains 36 monthly partitions from 2023 through 2025.
- Partition folders were preserved to support partition pruning, incremental ingestion, and source lineage.

### 5.4 SQL Server source

Database: `NorthStarOps`

Table: `dbo.ShipmentOperations`

The setup script creates the database, shipment table, primary key, and indexes on `OrderID` and `ModifiedUTC`. The CSV is loaded using `BULK INSERT` after changing the template path to one visible to the SQL Server service account.

### 5.5 Azure SQL source

Server: `northstar-sql-dev.database.windows.net`

Database: `northstar-db-dev`

Tables:

- `dbo.InventoryLive`
- `dbo.SupplierPurchaseOrders`

The tables use primary keys and `ModifiedUTC` indexes. SQL authentication was used for loading through SSMS. The same Azure SQL database is visible in SSMS because SSMS is only the management client; it is not a separate copy of the database.

### 5.6 Optional API source

The API pack contains:

- `openapi.yaml`, defining `GET /promotions`.
- `promotions.json`, containing 48 promotions.

The payload is a mock/static API source. It was not ingested by the final pipeline and no promotion dimension is present in the final semantic model. Forex was intentionally excluded because the project reports only in INR.

### 5.7 Deliberate data-quality defects

The source pack includes defects for Silver-layer practice:

| Check | Observed rows |
|---|---:|
| Duplicate sales-line IDs beyond unique count | 28 |
| Missing sales CustomerID | 60 |
| Negative sales quantity | 31 |
| Sales channel requiring trim | 41 |
| Orphan sales ProductID | 48 |
| Shipment promised date earlier than ship date | 21 |
| Delivered shipment with missing DeliveredDate | 16 |
| Inventory with negative OnHandQty | 22 |
| Inventory with ReservedQty greater than OnHandQty | 39 |

These are intentional test cases, not generation failures.

## 6. Azure and identity setup

### 6.1 Identity arrangement

The tenant contains multiple Entra identities. The operational pattern used was:

- `FabricUser@<tenant>.onmicrosoft.com` for Fabric authoring and capacity administration.
- An Azure administrator identity in the same tenant for subscription and resource administration.

The display names do not need to match. The critical requirement is that the Fabric identity exists in the same Entra tenant and receives the required Azure RBAC, Fabric capacity, workspace, and data-source permissions.

### 6.2 Resource group and Fabric capacity

1. Create resource group `rg-northstar-fabric-dev` in Central India.
2. Create Fabric capacity `northstarfabricf2`.
3. Select F2 and Central India.
4. Assign `FabricUser` as capacity administrator.
5. Confirm provisioning state **Succeeded** and resource status **Active**.
6. Assign the Fabric workspace to this capacity.

The capacity name uses lowercase letters and numbers only because hyphens were rejected by the Fabric capacity naming rule.

### 6.3 Azure Storage

1. Create StorageV2 account `northstarstgdev` in the project resource group.
2. Use Standard performance and LRS for the training workload.
3. Keep secure transfer enabled and minimum TLS at 1.2.
4. Keep anonymous Blob access disabled.
5. Create private container `northstar-raw`.
6. Upload the customer dimension and other intended raw files while preserving folders.
7. Retrieve a storage access key only when creating the Fabric connection; do not store it in Git or documentation.

Public network access was enabled for the development exercise. A production solution should restrict networking and prefer managed identity or service principal access.

### 6.4 Azure SQL

1. Create logical server `northstar-sql-dev` and database `northstar-db-dev` in Central India.
2. Use General Purpose serverless with low vCores and auto-pause for cost control.
3. Configure firewall access for the development client and Fabric connectivity.
4. Connect from SSMS using the Azure SQL server name, database name, and SQL administrator credentials.
5. Run the table-creation script.
6. Import `inventory_live.csv` and `supplier_purchase_orders.csv`.
7. Verify source row counts of 7,500 and 5,000.

No separate Microsoft account is required for Azure SQL. SQL authentication and Entra authentication are authentication methods, not separate Azure subscriptions.

### 6.5 On-premises gateway and SQL Server

1. Install the standard on-premises data gateway on the laptop/host that can reach local SQL Server.
2. Register the gateway using the work-or-school identity that owns or administers the Fabric connection.
3. Create database `NorthStarOps` in local SQL Server.
4. Create and populate `dbo.ShipmentOperations`.
5. In Fabric, create a SQL Server connection that uses the registered gateway and Windows authentication.
6. Verify that the gateway is online before pipeline execution.

The email shown during gateway registration is the gateway owner identity, not a notification mailbox requirement. The selected identity must be able to sign in to the tenant and administer the gateway.

## 7. Fabric workspace and connections

Workspace: `NorthStar-Fabric-DEV`

Capacity: `northstarfabricf2`, F2, Central India

Created connections:

- Azure Blob Storage
- Azure SQL Database
- On-premises SQL Server through the standard gateway
- Local Excel folder through the gateway

Lakehouse: `lh_northstar`

SQL analytics endpoint: automatically created for `lh_northstar`

## 8. Bronze ingestion pipeline

Pipeline: `pl_ingest_northstar`

The live pipeline contains these six activities:

| Activity | Source | Bronze purpose |
|---|---|---|
| `Copy_Blob_Customers_To_Bronze` | Azure Blob customers CSV | Land customer dimension |
| `Copy_Blob_Sales_To_Bronze` | Azure Blob partitioned sales CSVs | Land sales history |
| `Copy_Excel_MonthlyBudget_To_Bronze` | Excel workbook | Land planning budget |
| `Copy_SQLServer_Shipments_To_Bronze` | Local SQL Server through gateway | Land shipment operations |
| `Snapshot_AzureSQL_Inventory_To_Bronze` | Azure SQL InventoryLive | Capture current inventory snapshot |
| `Copy_AzureSQL_PO_To_Bronze` | Azure SQL SupplierPurchaseOrders | Land procurement transactions |

The pipeline does not currently contain an API activity or a notebook activity.

### 8.1 Recommended activity settings

For each Copy activity:

1. Use the saved Fabric connection rather than embedding credentials.
2. Read the correct file, worksheet, or SQL table.
3. Preserve source column names in Bronze.
4. Add ingestion metadata such as source system, source file/table, ingestion timestamp, and pipeline run ID.
5. Write to Lakehouse Files or Bronze Delta tables.
6. Enable fault logging and retain rejected-row details.
7. Use `ModifiedUTC` as the incremental watermark for SQL sources after the first full load.

### 8.2 Verified pipeline limitations

- No schedule or trigger is currently configured.
- No notebook activity is chained after ingestion.
- The promotions API is not in the pipeline.
- Run history was not exported to Git.
- Pipeline definitions were not exported as JSON into the repository.

## 9. Bronze, Silver and Gold design

### 9.1 Bronze layer

Bronze preserves the source structure and provides replayability. It should not silently repair business defects. Recommended Bronze names from the source-to-target mapping are:

- `brz_excel_budget`
- `brz_excel_employee`
- `brz_blob_sales`
- `brz_blob_customer`
- `brz_sqlserver_shipment`
- `brz_azuresql_inventory`
- `brz_azuresql_po`
- `brz_api_promotions`

### 9.2 Silver transformation specification

The live Fabric item `Notebook 1` currently contains only the default comments:

```python
# Welcome to your new notebook
# Type here in the cell editor to add code!
```

Therefore, it is not accurate to claim that the following rules are already implemented in that notebook. They are the required transformation specification for completing the notebook.

#### Common transformations

1. Read Bronze Delta tables or Bronze files.
2. Standardize column names and data types.
3. Trim strings and normalize blank strings to null.
4. Parse dates and UTC timestamps.
5. Remove duplicates using the business key and latest `ModifiedUTC`.
6. Add a data-quality status and rejection reason.
7. Create deterministic surrogate keys for dimensions.
8. Quarantine invalid rows rather than deleting them without trace.
9. Write cleaned Delta tables to the Silver layer with schema enforcement.

#### Customer transformations

- Deduplicate by `CustomerID`.
- Trim city, state, region, segment, and loyalty tier.
- Convert `MarketingConsent` to Boolean/integer flag.
- Validate join date.
- Generate `CustomerKey`.
- Send missing or invalid IDs to a rejection table.

#### Sales transformations

- Deduplicate `SalesLineID`, retaining the latest source timestamp.
- Reject or flag negative quantities according to the agreed business rule.
- Trim and standardize `Channel`.
- Validate ProductID and StoreID against conformed dimensions.
- Map missing CustomerID to an Unknown Customer member only if anonymous sales are permitted.
- Recalculate or validate gross sales, net sales, tax, and cost against quantity and unit values.
- Preserve year/month partition columns.

Sales was ingested for the broader architecture but is not present as a fact table in the final eight-table semantic model.

#### Inventory transformations

- Deduplicate `InventoryKey` by latest `ModifiedUTC`.
- Parse snapshot date from `SnapshotUTC`.
- Quarantine negative on-hand quantities.
- Flag rows where reserved quantity exceeds on-hand quantity.
- Recalculate `AvailableQty = OnHandQty - ReservedQty` or flag differences from the source value.
- Derive `AvailableStockValueINR = AvailableQty * UnitCostINR`.
- Derive `InventoryStatus`, such as Healthy, Reorder, or Stockout, using available quantity and reorder point.
- Generate ProductKey, StoreKey, and SnapshotDateKey.

#### Purchase-order transformations

- Deduplicate by `PurchaseOrderID` and latest `ModifiedUTC`.
- Standardize supplier and status values.
- Validate received quantity against ordered quantity.
- Derive `OutstandingQty = max(OrderQty - ReceivedQty, 0)`.
- Derive ordered, received, and outstanding values.
- Derive `ReceiptLeadTimeDays`.
- Derive `OnTimeReceiptFlag` from ReceivedDate and ExpectedDate.
- Generate date, product, store, and supplier keys.

#### Shipment transformations

- Deduplicate by `ShipmentID` and latest `ModifiedUTC`.
- Quarantine promised dates earlier than ship dates.
- Flag delivered rows with missing DeliveredDate.
- Derive `TransitDays` for delivered shipments.
- Derive `OnTimeDeliveryFlag` from DeliveredDate and PromisedDate.
- Normalize return flag and return reason.
- Generate ShipDateKey, PromisedDateKey, DeliveredDateKey, and SupplierKey.

#### HR and sensitive data

- Keep salary and National ID out of general-purpose Gold tables.
- Apply masking or restricted views in the SQL serving layer.
- Use OLS or separate models/workspaces for sensitive workforce data.
- Dynamic data masking is a SQL-layer control and is not a substitute for Power BI RLS/OLS.

### 9.3 Gold layer

The final semantic model uses these Gold Delta tables from schema `gold`:

- `dim_customer`
- `dim_date`
- `dim_product`
- `dim_store`
- `dim_supplier`
- `fact_inventory_snapshot`
- `fact_purchase_orders`
- `fact_shipments`

The live model identifies the source as Lakehouse `lh_northstar`, workspace `NorthStar-Fabric-DEV`, with storage mode **Direct Lake**.

## 10. DirectQuery versus Direct Lake

### 10.1 Actual final implementation

The final validated semantic model is Direct Lake over Gold Delta tables. Azure SQL inventory and purchase-order data is copied or snapshotted into the Lakehouse before analytics. The on-premises shipment data is also copied through the gateway.

### 10.2 Designed DirectQuery learning path

The original source mapping proposed:

- SQL Server shipments: DirectQuery plus historical copy.
- Azure SQL inventory: DirectQuery plus snapshots.
- Azure SQL purchase orders: DirectQuery or Import.

To create a DirectQuery version for learning:

1. In Power BI Desktop or a Fabric semantic model, choose Azure SQL Database.
2. Enter `northstar-sql-dev.database.windows.net` and `northstar-db-dev`.
3. Select DirectQuery.
4. Authenticate with SQL or Entra credentials.
5. Select `dbo.InventoryLive` and `dbo.SupplierPurchaseOrders`.
6. Add conformed dimension tables and relationships.
7. Keep transformations foldable so filtering and aggregation are pushed to Azure SQL.
8. Configure gateway only if the source is not publicly reachable; Azure SQL normally does not need the on-premises gateway.
9. Test query latency, concurrent load, and serverless resume delay.

This creates a composite-model exercise, but it is not the storage mode of the final Gold model. Direct Lake was retained because it provides low-latency access to OneLake data without importing a second copy into the semantic model.

## 11. Semantic model

Semantic model: `NorthStar Gold Semantic Model`

Verified inventory:

| Object | Count |
|---|---:|
| Tables | 8 |
| Columns | 78 |
| Partitions | 8 |
| Relationships | 13 |
| Explicit DAX measures | 55 |
| Security roles | 2 |

### 11.1 Star-schema relationships

The 13 relationships support role-playing dates and conformed dimensions:

| Dimension | Fact | Key | Use |
|---|---|---|---|
| dim_date | fact_inventory_snapshot | DateKey to SnapshotDateKey | Snapshot analysis |
| dim_product | fact_inventory_snapshot | ProductKey | Product inventory |
| dim_store | fact_inventory_snapshot | StoreKey | Store inventory |
| dim_date | fact_purchase_orders | DateKey to OrderDateKey | Active PO date |
| dim_date | fact_purchase_orders | DateKey to ExpectedDateKey | Inactive role-playing date |
| dim_date | fact_purchase_orders | DateKey to ReceivedDateKey | Inactive role-playing date |
| dim_product | fact_purchase_orders | ProductKey | Product procurement |
| dim_store | fact_purchase_orders | StoreKey | Store procurement |
| dim_supplier | fact_purchase_orders | SupplierKey | Supplier procurement |
| dim_date | fact_shipments | DateKey to ShipDateKey | Active shipment date |
| dim_date | fact_shipments | DateKey to PromisedDateKey | Inactive role-playing date |
| dim_date | fact_shipments | DateKey to DeliveredDateKey | Inactive role-playing date |
| dim_supplier | fact_shipments | SupplierKey | Supplier logistics |

`dim_customer` is intentionally disconnected in the final model because no Gold sales fact is present to carry CustomerKey. Creating an artificial relationship would be incorrect. The correct future fix is to add `fact_sales` with CustomerKey, ProductKey, StoreKey, DateKey, and promotion key.

### 11.2 DAX design

All report values use explicit measures; implicit aggregation was intentionally avoided. The full 55-measure catalog is maintained in [DAX_MEASURE_CATALOG.md](DAX_MEASURE_CATALOG.md).

The measure families are:

- Customer profile: 3
- Inventory: 14
- Procurement and branding: 22
- Logistics: 16

## 12. Security and governance

### 12.1 Row-level security

Role: `Supplier_Aster_RLS`

Filter:

```DAX
dim_supplier[SupplierName] = "Aster Supply"
```

Validated result:

- 1 supplier
- 493 purchase orders
- ₹569,800,483 ordered value
- 1,482 shipments

For production, replace the static filter with dynamic RLS using a security mapping table keyed by `USERPRINCIPALNAME()` and assign Entra groups rather than individual users.

### 12.2 Object-level security

Role: `Operations_OLS`

`dim_customer` metadata permission is `None`. A query that referenced the customer measure failed to resolve, confirming that the protected table was hidden from this role.

### 12.3 Column security and masking

- Power BI does not provide independent column-level security as a separate feature; use OLS at table or column metadata level where supported.
- Salary and National ID should be omitted from the general model or placed in a restricted table/model.
- Azure SQL dynamic data masking can mask SQL query results for non-privileged users, but privileged users and Power BI model owners may still access underlying data depending on permissions.
- RLS, OLS, SQL masking, sensitivity labels, and workspace roles solve different problems and should be combined.

### 12.4 Repository governance

The Git repository excludes:

- Raw datasets
- Passwords and SQL credentials
- Storage keys and SAS tokens
- Gateway recovery keys
- Local Power BI settings under `.pbi`

## 13. Power BI report

PBIP entry point: `NorthStar_Fabric_Report_Final.pbip`

The report is a live-connected thin report over `NorthStar Gold Semantic Model` and contains five pages and 42 visuals. It uses the NorthStar Retail logo and custom theme.

The page-by-page catalog, visual fields, business purpose, and decisions are documented in [REPORT_AND_DECISION_CATALOG.md](REPORT_AND_DECISION_CATALOG.md).

### 13.1 Date slicers

Each report page contains a relative-date slicer based on `dim_date[CalendarDate]`. This provides consistent period filtering across inventory, procurement, logistics, and supplier analysis.

### 13.2 Forecast

The Forecast & Detail page contains a native Power BI forecast on Ordered Value with:

- Unit: 7 days
- Forecast length: 10 units
- Ignore last: 0
- Confidence level: 95%

This is approximately a ten-week forecast, not a one-year forecast. To satisfy the original one-year requirement, change the time grain to month and forecast length to 12, or use a 365-day horizon when daily granularity is appropriate. Validate seasonality and keep the confidence interval visible.

## 14. Validated results and insights

| Metric | Validated result |
|---|---:|
| Customers | 15,000 |
| Calendar rows | 1,461 |
| Products | 250 |
| Stores | 30 |
| Suppliers | 10 |
| Inventory rows | 7,500 |
| Purchase orders | 5,000 |
| Shipments | 15,000 |
| Ordered value | ₹5,608,561,184 |
| Available stock value | ₹6,437,969,775 |
| Freight cost | ₹21,474,790 |
| On-time delivery | 33.4943% |
| PO fill rate | 77.2538% |

### 14.1 Management interpretation

1. **Delivery reliability is the strongest risk signal.** Only 33.49% of deliveries were on time. Operations should compare carriers and suppliers, isolate late lanes, and renegotiate service levels.
2. **PO fill performance leaves a material shortfall.** A 77.25% fill rate means approximately 22.75% of ordered quantity was not received in the measured context. Procurement should prioritize suppliers with high ordered value and low fill rate.
3. **Inventory capital requires segmentation.** Available stock value is approximately ₹6.44 billion. Management should use product, store, and status cuts to distinguish healthy availability from overstock and stockout risk.
4. **Freight cost requires carrier-level review.** ₹21.47 million in freight cost should be compared with shipment volume, delivered shipments, transit days, and return rate before selecting preferred carriers.
5. **Supplier actions should combine value and service.** Ordered value alone should not determine supplier importance; fill rate, on-time receipt, open orders, and receipt lead time must be reviewed together.

The synthetic values demonstrate analysis patterns. They should not be treated as real NorthStar financial performance.

## 15. Refresh and orchestration

### 15.1 Current state

- The workspace showed semantic-model **Next refresh: N/A**.
- The pipeline showed no next refresh and no configured schedule in the workspace list.
- No pipeline trigger is documented or exported.
- Direct Lake does not require an Import-model data refresh for the Gold Delta tables, but data ingestion and transformation still require orchestration.

### 15.2 Recommended production schedule

| Time (IST) | Step | Dependency |
|---|---|---|
| 05:30 daily | Blob customers and sales ingestion | Source files available |
| 05:45 daily | Excel budget/master ingestion | Gateway online |
| Every 4 hours or agreed SLA | Azure SQL inventory snapshot | Azure SQL available |
| 06:00 daily | Azure SQL purchase-order ingestion | Azure SQL available |
| 06:10 daily | SQL Server shipment ingestion | Gateway and local SQL online |
| After all ingestion succeeds | Execute Silver/Gold notebook | All Bronze activities successful |
| After notebook succeeds | Run validation checks | Gold tables committed |
| After validation | Notify on failure or publish freshness status | Validation successful |

For an F2 training environment, run the schedule only during a controlled active-capacity window, then pause the capacity.

## 16. Power BI app, endorsement and sensitivity

Verified workspace state:

- Power BI app: **not created**.
- Report included in app: **No**.
- Endorsement: **not set**.
- Sensitivity label: **not set**.

Recommended release steps:

1. Complete the notebook and scheduled orchestration.
2. Apply a sensitivity label suitable for internal operational data.
3. Promote the semantic model after owner validation.
4. Request certification only after data ownership, refresh SLA, lineage, security, and support are approved.
5. Create a Power BI app with the report and limited audience groups.
6. Test RLS/OLS using app-user identities before production release.

## 17. Git and PBIP lifecycle

The PBIP structure is stored under `powerbi/` so report JSON, pages, visuals, and theme changes can be reviewed in Git. The repository should be connected to a development workflow with feature branches and reviewed pull requests.

Recommended branching:

```text
main                 production-ready documentation and PBIP
develop              integrated development
feature/<work-item>  isolated report, model, notebook, or pipeline change
```

Fabric Git integration should use separate DEV, TEST, and PROD workspaces where licensing permits. Do not use the public Git repository for secrets or raw customer/HR data.

## 18. Cost-control procedure

### Start

1. Resume `northstarfabricf2`.
2. Wait until Azure shows **Active**.
3. Open `NorthStar-Fabric-DEV`.
4. Confirm the on-premises gateway is online.
5. Expect a cold-start delay for Azure SQL serverless.

### Stop

1. Confirm notebooks, pipelines, model changes, PBIP, and documentation are saved.
2. Allow active jobs to finish.
3. Pause `northstarfabricf2`.
4. Leave Azure SQL auto-pause enabled.
5. Retain only necessary Blob files; Storage accounts cannot be paused.

## 19. Completion matrix

| Deliverable | Status | Evidence or remaining action |
|---|---|---|
| Synthetic multi-source dataset | Complete | 105,248 records and manifest |
| Azure Blob source | Complete | Storage account and private container |
| Azure SQL source | Complete | Inventory and PO tables |
| Local SQL Server source | Complete | Shipment table and gateway connection |
| Excel source | Complete | Workbook and folder connection |
| Optional promotions API | Not integrated | Add Web/REST activity when required |
| Bronze pipeline | Partially complete | Six activities exist; export definition and validate runs |
| Silver/Gold notebook | Not implemented in notebook | Replace placeholder with transformation code |
| Gold Lakehouse tables | Complete for final model | Eight Direct Lake tables validated |
| Semantic model | Complete | 8 tables, 13 relationships, 55 measures |
| RLS and OLS demonstrations | Complete | Supplier RLS and customer OLS validated |
| Dynamic RLS | Recommended | Add user-to-supplier/region security bridge |
| SQL dynamic masking | Recommended | Apply to sensitive HR fields if HR is activated |
| Power BI report | Complete for current six-page scope | Six pages and 49 visuals; sales page added 26 December |
| One-year forecast | Not complete | Sales forecast configured to 12 months but rendered horizon is only about ten days |
| Scheduled orchestration | Not configured | Add pipeline schedule and notebook dependency |
| Power BI app | Not created | Create after production acceptance |
| Endorsement | Not set | Promote/certify after governance approval |
| Sensitivity label | Not set | Apply before app release |
| PBIP in Git | Complete | Source-controllable report definitions |

## 20. Final acceptance checklist

Before calling the solution production-ready:

- [ ] Export the Fabric pipeline definition to source control.
- [ ] Implement and source-control the Silver/Gold notebook.
- [ ] Add data-quality rejection tables and reconciliation checks.
- [ ] Chain the notebook after all six Bronze activities.
- [ ] Configure the agreed schedule and failure notifications.
- [ ] Extend the forecast to a true one-year horizon.
- [x] Add `fact_sales` and connect it to date, product, store, and customer dimensions.
- [ ] Implement dynamic RLS with Entra groups/security mapping.
- [ ] Apply salary/National ID protection before enabling HR analytics.
- [ ] Apply sensitivity labels and ownership metadata.
- [ ] Promote or certify the semantic model under governance approval.
- [ ] Create and test the Power BI app.
- [ ] Run performance, security, refresh, disaster-recovery, and cost tests.

## 21. Interview-ready project summary

NorthStar Retail is a multi-source Microsoft Fabric analytics solution using Excel, Azure Blob Storage, Azure SQL, an on-premises SQL Server gateway, and an optional REST payload. Fabric Data Factory lands the active feeds into a medallion design; the Excel feed remains blocked by its gateway connection. Nine Gold Lakehouse tables serve a Direct Lake semantic model with 17 relationships, 60 explicit DAX measures, and RLS and OLS demonstrations. A branded six-page Power BI report provides sales, inventory, procurement, logistics, supplier, and forecasting analysis. The annual forecast has not yet passed horizon validation. The project also demonstrates PBIP source control, GitHub governance, Azure SQL serverless, Fabric F2 cost control, and a clear production-hardening backlog.
