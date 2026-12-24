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
