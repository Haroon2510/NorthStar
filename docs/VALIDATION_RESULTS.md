# Validation Results

Validation was executed against the Fabric semantic model `NorthStar Gold Semantic Model` in workspace `NorthStar-Fabric-DEV`.

## Model inventory

| Object | Count |
|---|---:|
| Tables | 8 |
| Columns | 78 |
| Partitions | 8 |
| Relationships | 13 |
| Explicit DAX measures | 55 |
| Security roles | 2 |

## Baseline acceptance query

| Metric | Result |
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

The acceptance query completed in approximately 649 ms during final validation.

## Security tests

### Supplier RLS

Role: `Supplier_Aster_RLS`

Filter: `dim_supplier[SupplierName] = "Aster Supply"`

Observed results:

- Suppliers visible: 1
- Purchase orders: 493
- Ordered value: ₹569,800,483
- Shipments: 1,482

### Customer OLS

Role: `Operations_OLS`

`dim_customer` metadata permission was set to `None`. A query referencing the customer measure failed to resolve, confirming that the protected customer table was not available to the role.

## Report verification

All five report pages opened against the live semantic model. Branding, logo, explicit-measure visuals, supplier ranking, the supplier matrix, and date slicing were visible. The final report was saved as `NorthStar_Fabric_Report_Final.pbip`.

## Live Lakehouse validation and repair — 23 December 2026

The Fabric notebook `nb_northstar_lakehouse_audit` ran against `lh_northstar` in `NorthStar-Fabric-DEV`. It found all 16 expected tables: four Bronze, four Silver, and eight Gold. The operational Bronze-to-Silver checks passed with matching row counts and no null or duplicate Silver keys:

| Dataset | Bronze rows | Silver rows | Null keys | Duplicate keys |
|---|---:|---:|---:|---:|
| Customers | 15,000 | 15,000 | 0 | 0 |
| Inventory | 7,500 | 7,500 | 0 | 0 |
| Shipments | 15,000 | 15,000 | 0 | 0 |
| Supplier purchase orders | 5,000 | 5,000 | 0 | 0 |

The first Gold foreign-key audit passed eight of nine checked links. `fact_shipments[ShipDateKey]` had 4,915 rows without a matching `dim_date[DateKey]`, because the date dimension started at 2024-01-01 while shipment history started at 2023-01-01. The notebook appended 365 missing 2023 dates using the existing date-dimension schema. A follow-up check reported 1,826 calendar rows, zero orphan ship dates, and zero duplicate date keys.

The earlier 1,461-row calendar figure above is the **pre-repair** semantic-model baseline. The Direct Lake model and report should be checked for the new dates after Fabric metadata synchronization; that step is not yet evidenced here.

## Prepared sales source audit — 23 December 2026

The local audit read the original `02_azure_blob/sales/year=*/month=*/*.csv` files without modifying them. It confirmed 36 files, 36 date partitions, and 60,000 raw rows from 2023-01-01 through 2025-12-28. All order dates matched their file partitions. It found 28 duplicate SalesLineID rows, 60 blank CustomerID values, 41 Channel values with surrounding spaces, and 31 negative quantities. These are expected Silver-layer transformation cases. The raw NetSalesINR sum of ₹2,001,657,449 has not been deduplicated or adjusted for returns and should not be presented as an approved KPI.

The files are not yet uploaded to Azure Blob, and the sales copy activity remains deactivated. No sales Bronze, Silver, or Gold result has been validated in Fabric.

## Live continuation — 24 December 2026

- Azure storage account `northstarstgdev`, container `northstar-raw`, was inspected again. The container still showed only `customers.csv`; no `sales/` folder or sales CSV was visible.
- `northstarfabricf2` was resumed to **Active** for the Fabric checks and confirmed **Paused** afterward.
- The standard on-premises gateway Windows service (`PBIEgwService`) was **Running** with Automatic startup. In `pl_ingest_northstar`, the deactivated `Copy_Excel_MonthlyBudget_To_Bronze` activity still had blank directory, file, and sheet values. Fabric's source browse and connection test returned **Internal Server Error**. This does not identify the underlying connection fault; check the gateway mapping, permissions, and folder path before activation.
- The pipeline's **Validate** command reported no errors, but sales and Excel copy activities are deactivated. Validation is not evidence that either source can ingest.
- `NorthStar Gold Semantic Model` was switched to Editing mode and its **Refresh** operation was run. The refresh progress dialog closed without a visible error. A post-refresh DAX row-count check was not performed, so the semantic-model calendar extension is still unverified.
- Neither the full pipeline nor the deactivated activities were run. Sales Bronze, Silver, Gold, relationships, and report measures remain pending.

## Sales continuation — 24–25 December 2026

The user uploaded `sales_all_2023_2025.csv` to `northstar-raw/sales/`. The `Copy_Blob_Sales_To_Bronze` activity was corrected to use its 16 sales-column mappings and the `bronze.sales_raw` overwrite target. A sales-only run of `pl_ingest_northstar` (`93e19794-0e0c-4915-a470-3e2ad5351dbd`) succeeded: one file read and 60,000 rows copied. The four operational copy activities were restored to Activated afterward; Excel remains Deactivated pending its gateway connection repair.

On 25 December, live notebook checks against `lh_northstar` confirmed the saved table counts:

| Table | Rows |
|---|---:|
| `bronze.sales_raw` | 60,000 |
| `silver.sales` | 59,972 |
| `silver.sales_exceptions` | 76 |
| `gold.fact_sales` | 59,924 |

The 76 exceptions comprise 28 duplicate `SalesLineID` records and 48 lines whose `ProductID` is absent from `gold.dim_product`. The unmatched product lines remain in Silver but are excluded from the Gold fact. Sixty Gold rows have a null customer key and are marked with `MissingCustomerFlag`; they remain in overall sales totals. Negative quantities are retained as returns. The Gold fact has 59,924 distinct sales-line IDs, covers 2023-01-01 through 2025-12-28, and has no orphan date keys. The deployed transformation is reproduced in `fabric/notebooks/02_sales_to_gold.py`.

`fact_sales` was added to `NorthStar Gold Semantic Model` as a Direct Lake table. Four active, many-to-one, single-direction relationships were created to `dim_date` (`OrderDateKey`), `dim_product` (`ProductKey`), `dim_store` (`StoreKey`), and `dim_customer` (`CustomerKey`). Five explicit DAX measures were created in `fact_sales`: `Net Sales`, `Sales Lines`, `Net Units Sold`, `Gross Margin INR`, and `Gross Margin %`. `Gross Margin %` uses percentage formatting. The model therefore has 9 tables, 17 relationships, and 60 explicit measures if the previously recorded 55-measure baseline is unchanged.

A live DAX acceptance query returned 59,924 sales lines, ₹1,998,907,024 net sales, 168,131 net units, and ₹677,580,389 gross margin. A year-grouped DAX query returned 2023: 20,006 lines / ₹667,853,081; 2024: 20,043 / ₹662,040,557; 2025: 19,875 / ₹669,013,386. This confirms that the date dimension filters `fact_sales`. F2 `northstarfabricf2` was confirmed **Paused** after the checks.

## Sales report continuation — 26 December 2026

- The live `NorthStar Fabric Report` in `NorthStar-Fabric-DEV` was saved with a sixth page, `Sales Performance`. Viewing mode confirmed five explicit-measure KPI cards, a Net Sales by CalendarDate line chart, and a Net Sales by Channel bar chart.
- Displayed KPIs: Net Sales 2.00bn, Gross Margin 33.90%, Net Units Sold 168K, Sales Lines 60K, and Gross Margin INR 677.58M. These rounded display values agree with the exact DAX results above.
- Channel bar values visible in the report: Mobile App ₹503,947,338; Marketplace ₹501,213,217; Web ₹499,054,712; Store ₹494,691,757. Their sum is ₹1,998,907,024, matching the Net Sales acceptance result.
- Native line-chart forecasting was switched on, with `Months` and forecast length `12` selected at 95% confidence. The saved rendered forecast still exposed only daily points through 7 January 2026. This does **not** validate a full-year projection.
- The local PBIP page metadata and seven visual definitions were generated and checked for JSON validity. Opening the revised PBIP in Power BI Desktop has not yet been tested. The local PBIP does not contain the native forecast setting.
- Azure showed `northstarfabricf2` as **Paused** after the report session. Azure SQL state was not inspected or changed.

## Operational Silver and DQ validation — 27 December 2026

| Dataset | Bronze rows | Staged Silver rows | Duplicate keys | Existing Silver rows |
|---|---:|---:|---:|---:|
| Customers | 15,000 | 15,000 | 0 | 15,000 |
| Inventory | 7,500 | 7,500 | 0 | 7,500 |
| Supplier purchase orders | 5,000 | 5,000 | 0 | 5,000 |
| Shipments | 15,000 | 15,000 | 0 | 15,000 |

`03_operational_silver` passed row-count and unique-key assertions and wrote separate staged tables. The initial run incorrectly flagged Blob customer join dates because the source uses `dd-MM-yyyy`; after adding that format, the rerun succeeded and `silver.dq_exceptions_operational_stage` showed 98 rows, with no customer date rule among the visible exceptions. These align with the documented 22 negative on-hand, 39 reserved-over-on-hand, 21 promise-before-ship, and 16 delivered-date-missing violations. Rule violations can overlap within a record.

`04_operational_dq` ran successfully after the first notebook's Spark session was stopped. Its printed control total was **42,500 staged rows and 98 violations**. It published rule summary, high-severity review queue, and run history Delta tables. The first attempt was rejected by Fabric's F2 Spark concurrency limit (HTTP 430); no capacity upgrade was made. Azure subsequently showed the F2 capacity as **Paused**. Promotion of the staged tables, Gold rebuild, and report regression checks remain outstanding.
