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

## Operational Gold replay — 28 December 2026

`05_operational_gold_stage` ran in `NorthStar-Fabric-DEV` against `lh_northstar`. It read the four staged Silver tables, reused the existing dimension keys, and wrote `gold.stage_dim_customer`, `gold.stage_fact_inventory_snapshot`, `gold.stage_fact_purchase_orders`, and `gold.stage_fact_shipments`. It also wrote row comparisons to `gold.dq_operational_stage_comparison` and numeric controls to `gold.dq_operational_control_comparison`. The notebook did not replace report-serving Gold tables.

| Gold table | Silver rows | Gold stage rows | Current Gold rows | Rows only in stage | Rows only in current |
|---|---:|---:|---:|---:|---:|
| `dim_customer` | 15,000 | 15,000 | 15,000 | 0 | 0 |
| `fact_inventory_snapshot` | 7,500 | 7,500 | 7,500 | 0 | 0 |
| `fact_purchase_orders` | 5,000 | 5,000 | 5,000 | 0 | 0 |
| `fact_shipments` | 15,000 | 15,000 | 15,000 | 0 | 0 |

The final run completed in Fabric and passed business-key, required dimension-key, date-key, row-count, and bidirectional row-difference checks. All 12 recorded quantity and monetary/flag control totals matched current Gold. Investigation of earlier stage differences found a supplier-name case mismatch (`BluePeak Trading` versus `Bluepeak Trading`) affecting 494 purchase orders, title-case versus uppercase `POStatus` affecting 5,000 purchase orders, and `DHL` versus `Dhl` affecting 3,038 shipments. The replay now applies the existing Gold conventions and has zero row differences. These were mapping differences, not added or dropped records.

The staged Silver and Gold tables remain separate from serving tables while the 98 source-quality violations are reviewed. An exact replay confirms reproducibility; it does not by itself prove that the source-quality issues are resolved.

## Transformation pipeline acceptance — 29 December 2026

The first manual run of `pl_transform_northstar` (run ID `2e9c65cb-d88c-4c8f-bc39-318af3c41d08`) was checked in Fabric. The pipeline status was **Succeeded**. Its success-linked activities also showed **Succeeded**: `silver_operational_stage` began 28 December at 2:57:16 PM and ran 27m 54s; `operational_dq_gate` began at 3:25:10 PM and ran 51s; `gold_operational_stage` began at 3:26:02 PM and ran 2m 51s. This validates the staged transformation chain, not the Bronze ingestion chain or a scheduled run. The long first Silver duration is observed runtime; no performance conclusion is drawn from one run.

The F2 capacity was **Active** when checked on 29 December. The run did not replace report-serving Silver or Gold tables, and the 98 source-quality violations still require review before a promotion decision.

## Full Bronze and staged transformation rerun — 30 December 2026

The F2 capacity was resumed for this manual check. Fabric pipeline `pl_ingest_northstar` completed with status **Succeeded** (run ID `9edcd3f4-9837-4dab-a77c-2f0ed6f840f1`). Its active copy outputs reported these `rowsCopied` values:

| Bronze source | Rows copied |
|---|---:|
| Blob customers | 15,000 |
| Blob sales | 60,000 |
| Local SQL Server shipments through the gateway | 15,000 |
| Azure SQL inventory | 7,500 |
| Azure SQL supplier purchase orders | 5,000 |

The Excel monthly-budget activity was still **Deactivated** and is not included in that success. Its source connection `con_excel_northstar_planning` returned `Internal Server Error` on Test connection and on sheet browsing. The workbook contains a `Monthly Budget` sheet, which was entered in the activity and saved. The local gateway service was Running, the SQL Server gateway connection tested successfully, and the folder and workbook had read access for local Users. Those checks do not establish the cause of the Excel connector error. The workbook has not been ingested. The copy output's `dataConsistencyVerification` flag was `NotVerified`; the observed copy counts are not a full source-to-serving reconciliation.

After Bronze, `pl_transform_northstar` was run manually (run ID `28f284a9-a21c-4e54-bd1a-cc151e4def8d`). The pipeline and all three activities showed **Succeeded**: `silver_operational_stage` 2m 42s, `operational_dq_gate` 1m 7s, and `gold_operational_stage` 2m 6s. The Gold notebook output separately reported Spark run status `Succeeded`. This confirms a repeatable staged chain following the current Bronze snapshot. It does not establish promotion to the report-serving tables, an automated end-to-end trigger, scheduled refresh, or a report regression check. The existing 98 staged source-quality violations remain a promotion decision item.

The optional promotions reference payload was locally checked: 48 unique promotion codes, 16,742 nonblank promotion references in the prepared 60,000-row sales CSV, and no unmatched nonblank codes. `fabric/notebooks/07_promotions_reference.py` and its notebook file were prepared to normalize that synthetic payload into Bronze, Silver, and Gold reference tables. A `Files/api` folder was created in the Lakehouse, but the Chrome file picker did not open for the upload, so the payload and notebook were **not deployed or run**. This is a simulated API payload, not a live REST integration.

## Excel monthly budget Bronze ingestion — 30 December 2026

The `con_excel_northstar_planning` on-premises folder connection tested successfully. Previewing the original `NorthStar_Planning_HR_MasterData.xlsx` then returned Fabric error `21352`: its NPOI Excel reader rejected OOXML date cells marked `t="d"` with `Requested value 'd' was not found`. A converted full workbook and a minimal budget-only workbook were valid local XLSX files but still gave a generic Fabric preview error. Opening the minimal workbook in Excel and saving it as `01_excel/NorthStar_Monthly_Budget_ExcelResaved.xlsx` resolved the gateway preview failure. The original workbook was left untouched. The successful preview displayed the `Monthly Budget` sheet and its expected columns.

`Copy_Excel_MonthlyBudget_To_Bronze` now points to that Excel-saved workbook, uses `Monthly Budget` with **First row as header**, maps the nine budget columns by name, overwrites the dedicated `bronze.monthly_budget_raw` Lakehouse table, and is **Activated**. Pipeline validation reported no errors. Manual `pl_ingest_northstar` run `3e271a80-adac-49a8-bb5b-0193715acab9` reported **Succeeded** with all six activities **Succeeded**. The Excel output reported one file read, **1,920 rows read and 1,920 copied**, no errors, and 17 seconds of copy duration. The six-source Bronze copy total for this run is 104,420 rows using the previously measured five-source total of 102,500 plus the Excel output. The Excel output reported `dataConsistencyVerification: NotVerified`, so this is copy evidence rather than a full source-to-serving reconciliation.

At this point in the 30 December work, the budget table had not yet been transformed into Silver or Gold, joined to the semantic model, or added to the report. No automatic refresh, production schedule, API integration, or post-load report regression was established by this ingestion run. Azure showed the Fabric F2 capacity status as **Paused** after the run.

A budget Silver/Gold staging notebook was prepared locally as `fabric/notebooks/08_budget_to_gold_stage.py` and `.ipynb`. Static syntax and notebook structure checks were performed locally before its live run documented below.

Azure subsequently showed `northstarfabricf2` status **Paused**. Azure SQL serverless was not manually changed in this session.

## Monthly budget Silver, Gold, and semantic model — 30 December 2026

Fabric notebook `08_budget_to_gold_stage` was created in `NorthStar-Fabric-DEV`, attached to `lh_northstar`, and run successfully. The staging cell completed 20 of 20 Spark jobs. It enforced 1,920 rows at the unique month-region-channel-category grain, valid first-of-month dates, four regions, four channels, ten categories, `StoreID=ALL`, numeric target bounds, and date-key coverage in `gold.dim_date`. Its output reported the same controls for Bronze, Silver stage, and Gold stage: **1,920 rows**, **₹5,704,607,395.00 revenue budget**, and **₹269,186,719.00 freight budget**. It wrote `silver.stage_monthly_budget` and `gold.stage_fact_monthly_budget`.

A second notebook cell checked the staged row count, 1,920 distinct `BudgetKey` values, and exact revenue/freight controls before promoting the data to `gold.fact_monthly_budget`. The promotion cell completed 18 of 18 Spark jobs. Its output confirmed **1,920 serving rows** and the same two monetary controls. This promotion affects only the new budget fact; it does not replace the four operational serving tables with unresolved source-quality exceptions.

The Gold budget fact was added as the eleventh table in `NorthStar Gold Semantic Model` using Direct Lake. Its `MonthDateKey` has an **active many-to-one, single-direction** relationship to `dim_date[DateKey]`. Four explicit DAX measures were saved:

```DAX
Budget Revenue INR = SUM(fact_monthly_budget[RevenueBudgetINR])
Budget Freight INR = SUM(fact_monthly_budget[FreightBudgetINR])
Budget Gross Profit Target INR =
    SUMX(fact_monthly_budget,
         fact_monthly_budget[RevenueBudgetINR] * fact_monthly_budget[GrossMarginPctTarget])
Budget Gross Margin Target % =
    DIVIDE([Budget Gross Profit Target INR], [Budget Revenue INR])
```

The margin measure was formatted as a percentage with two decimal places. A live DAX query returned **1,920 rows**, **₹5,704,607,395 revenue**, **₹269,186,719 freight**, **₹1,708,355,704.91 gross profit target**, and **0.3 gross margin target**. This independently confirms the model can read the serving Gold fact and evaluate the new measures.

The budget covers January–December 2026. The current actual sales fact ends 28 December 2025; an actual-versus-budget variance would therefore compare non-overlapping periods and is not yet a valid live KPI. No automatic budget transformation pipeline, production schedule, or current-period source refresh was added in this session. Azure showed `northstarfabricf2` as **Paused** after the model checks. Azure SQL serverless was not manually changed.

## 2026 budget report page — 30 December 2026

`NorthStar Fabric Report` gained a ninth page, **2026 Budget Plan**, in `NorthStar-Fabric-DEV`. Four KPI cards use the four explicit budget measures. A line chart plots `Budget Revenue INR` by budget `Month`; a clustered bar chart plots it by budget `Region`. A page note states the January–December 2026 planning period, the 28 December 2025 actual-sales cutoff, and the aggregate `StoreID=ALL` scope. The page was saved; it was reopened in Viewing mode and the four cards and both charts rendered. The visible KPI values included ₹5.70bn revenue budget, ₹269.19m freight budget, ₹1.71bn gross profit target, and **29.95%** weighted margin target. The DAX query returned the margin as `0.3` at its displayed precision; the card shows its more precise formatted value. The gross profit measure's initial default dollar currency format was changed to a neutral decimal format, and the card was verified without a dollar symbol.

The four budget measures were initially created with `dim_customer` as their model home table. Moving them to the budget fact caused saved visuals to report broken fields, so their home table was restored and all six data visuals rendered again. Their DAX formulas still reference only `fact_monthly_budget`. A future measure-home cleanup must rebind the report visuals and rerun the visual regression check. The capacity was resumed for report work and verified **Paused** afterward.

The report was then exported as a live-connected PBIX, because embedding a Direct Lake model was unavailable. The local export is `powerbi/NorthStar_Fabric_Report_Service_2026-12-30_Budget.pbix` and is excluded from Git. `powerbi/sync_budget_page.py` copied the ninth page definition into the PBIP. The exported page has four KPI cards, a line chart, a clustered bar chart, a title, a scope note, and an empty text box. All nine page definitions and their JSON files parse locally. This verifies the source-controlled definition, not Desktop rendering or connection to the live model. Azure showed F2 **Paused** after the export; Azure SQL serverless was not manually changed.

## Twelve-month sales forecast baseline — 29 December 2026

Fabric notebook `06_sales_forecast_12m` ran successfully against `gold.fact_sales` and wrote `gold.sales_forecast_12m` without changing the sales fact, semantic model, or report. Its 19 Spark jobs succeeded. The source's latest sale date is **28 December 2025**. To avoid treating the partial December source month as complete, the notebook trained through **November 2025** and generated exactly 12 forecast rows from **December 2025 through November 2026**, alongside monthly actual rows. The forecast total is **₹669,749,552.89**. The raw year-over-year factor was **1.0037758406**, inside the notebook's 0.70–1.30 bounds. A seasonal-naive backtest on the last 12 complete months yielded **WAPE 3.0973%**; that backtest measures the unadjusted prior-year baseline, not confidence bounds for the new forecast.

This proves a 12-month horizon after the available complete history. As of 29 December 2026, that horizon is already historical because the source has not been refreshed since 2025. It should not be presented as a forward forecast for today's operating decisions. The table still needs to be added to a semantic model and a clearly labeled report visual. The notebook's Spark session was stopped after execution.

After the session, Azure showed `northstarfabricf2` status **Paused**. Azure SQL serverless was not manually resumed or changed in this session.

## Business Insights report continuation — 29 December 2026

The live `NorthStar Fabric Report` was saved with a seventh page, `Business Insights`, in `NorthStar-Fabric-DEV`. The page was reopened in Viewing mode and showed four new, rendered charts: an `Ordered Value` supplier treemap, a `Net Sales` by channel waterfall, a 100% stacked `Net Sales` by year and channel chart, and a channel scatter comparing `Net Sales`, `Gross Margin %`, and `Net Units Sold` bubble size. The scatter showed four separate channel points. The waterfall channel values were Mobile App ₹503,947,338, Marketplace ₹501,213,217, Web ₹499,054,712, and Store ₹494,691,757, totaling ₹1,998,907,024. The new visual fields use existing explicit DAX measures; no implicit numeric aggregation was used.

The report was exported from Fabric as a **live-connected** `.pbix` copy because the Direct Lake model cannot be downloaded with embedded data. The copy is saved at `powerbi/NorthStar_Fabric_Report_Service_2026-12-29.pbix`. An attempt to open it in Power BI Desktop after pausing F2 returned **404 Not Found** from the remote server. This does not establish whether the pause caused the error. The seventh page's five JSON files were then copied from the export into the PBIP with `powerbi/sync_business_insights_page.py`. JSON parsing and page metadata checks found seven PBIP pages and 53 visuals, including exactly four visuals on the new page. Desktop rendering of the updated PBIP still needs validation when the model is reachable.

The F2 capacity was resumed for the report work and confirmed **Paused** in Azure afterward. Azure SQL serverless was not manually resumed or changed in this session.

## Operational exception impact review — 29 December 2026

`fabric/validation/audit_operational_exceptions.py` read the original synthetic inventory and shipment CSVs without writing or exporting source records. Its rule counts exactly match Fabric's 98 staged Silver violations:

| Rule | Violations |
|---|---:|
| Negative on-hand quantity | 22 |
| Reserved quantity exceeds on-hand | 39 |
| Promised delivery before shipment date | 21 |
| Delivered status with missing delivery date | 16 |

The 98 violations occur on **76 distinct records**: 39 of 7,500 inventory rows and 37 of 15,000 shipment rows. Multiple rules can affect one record. The affected inventory rows have an absolute available-stock-value magnitude of **₹6,587,694**; this is a measure of potential metric distortion, not a financial loss. The affected shipment rows have **₹50,027** in freight cost; this is exposure for review, not a claim that freight was misstated. The exceptions remain visible and staged rather than silently corrected or promoted.

## Forecast semantic model and report — 29 December 2026

`gold.sales_forecast_12m` was added to the live Direct Lake semantic model as its tenth table. Its `MonthStart` column has an active many-to-one, single-direction relationship to `dim_date[CalendarDate]`. Two explicit measures were created: `Actual Sales (Monthly) INR` and `Forecast Sales INR`, each filtering `SeriesType` before summing `NetSalesINR`. The report was saved with an eighth page, `Sales Forecast Review`, showing both measures against month. The rendered chart shows actual sales from January 2023 through November 2025 and a forecast from December 2025 through November 2026. A visible text note warns that this is a historical method demonstration because the source sales end on 28 December 2025.

The report was exported as a live-connected PBIX and the saved forecast page's definition was synchronized into the local PBIP. Its page metadata and two visual JSON files parse successfully. This does not validate the PBIP in Power BI Desktop or make the forecast usable for current decisions. Azure subsequently showed the F2 capacity as **Paused**.

## Four-step transformation run and PBIP Desktop check — 31 December 2026

The F2 capacity was resumed for validation. In `pl_transform_northstar`, `budget_stage_and_promote` was added after `gold_operational_stage`, using the live `08_budget_to_gold_stage` notebook. Fabric's pipeline validation reported **no errors** and the pipeline save succeeded. Manual run `4ec56923-54ee-4e37-9666-09b6f0ff16c9` finished **Succeeded** with all four activities **Succeeded**: `silver_operational_stage` (2m28s), `operational_dq_gate` (2m06s), `gold_operational_stage` (2m20s), and `budget_stage_and_promote` (1m21s). The fourth notebook checks and promotes only the 1,920-row budget fact. This was a manual run; the six-source Bronze ingestion pipeline is still separate, and there is no automatic trigger or production schedule. The 98 operational rule violations remain unresolved and the four operational serving tables were not promoted.

The Fabric report's ninth page was reopened after the run. Its four KPI cards rendered ₹5.70bn budget revenue, ₹269.19m freight, ₹1.71bn gross profit target, and 29.95% target gross margin. The monthly line chart and regional bar chart also rendered. The local PBIP then opened in Power BI Desktop, connected live to `NorthStar Gold Semantic Model`, and displayed nine pages. On the budget page, the month and region charts rendered with budget data, but the four KPI cards remained blank in the observed Desktop session. The service report is therefore verified; full Desktop rendering is a remaining validation issue. The Azure F2 pause request was submitted after these checks; a subsequent Azure capacity overview showed **Paused** with a **Resume** button. Azure SQL serverless was not manually changed.

## Simulated promotion reference and source controls — subsequent session

The original synthetic `promotions.json` was uploaded by the user to Azure Blob `northstarstgdev/northstar-raw/api/` and verified there as an 11.1 KiB file. Fabric copy job `cj_promotions_blob_to_lakehouse` ran once and showed **Succeeded**, one file read and one file written. Its generated destination filename was manually renamed in `lh_northstar` to `Files/api/promotions.json` (shown as 11 KB). No schedule or stable rerun naming is established.

The live `07_promotions_reference` notebook, attached to `lh_northstar`, ran all **20 of 20** Spark jobs and printed **“Published 48 promotions; 48 fact codes mapped.”** It validates source shape, dates, discount bounds, unique codes, and nonblank fact-code coverage before writing `bronze.promotions_api_raw`, `silver.promotions`, and `gold.dim_promotion`. Its Spark session was stopped after the run. In `NorthStar Gold Semantic Model`, `gold.dim_promotion` was added as the twelfth table. The saved relationship list then showed `fact_sales (PromotionCode)` → `dim_promotion (PromotionCode)`, **many to one, single direction, active**. This verifies the model metadata and notebook output; no promotion report visual or DAX regression query was run. The payload simulates an API response and does not prove a live REST connection.

`fabric/validation/audit_source_controls.py` was run read-only against the original local source files. The captured aggregate baseline is `SOURCE_CONTROL_BASELINE.json`: customers 15,000 rows; raw sales 60,000 rows with 28 duplicate `SalesLineID` rows and ₹2,001,657,449 raw net sales; inventory 7,500; purchase orders 5,000; shipments 15,000. The latter four sources also record their latest source-modification timestamps. These controls are inputs for future reconciliation and incremental tests, not a claim that current Bronze tables were reloaded or that an incremental merge exists.

After the live model work, Azure showed `northstarfabricf2` **Paused** with a **Resume** button. Azure SQL serverless was not manually changed in this session.

## Promotion Impact report page — 1 January 2027

Azure F2 `northstarfabricf2` was resumed and showed **Active** before report authoring. In the existing `NorthStar Fabric Report`, the saved tenth page **Promotion Impact** contains two charts bound to the explicit `fact_sales[Net Sales]` measure: a clustered bar by `dim_promotion[PromotionName]` and a clustered column by `dim_promotion[Channel]`. Each visual has an `is not blank` filter on its promotion dimension field, so unassigned sales do not dominate the chart. A text box states that scope. The page was saved and reopened in **Viewing** mode; the first chart rendered named campaigns and the second rendered Web, Mobile App, Store, and Marketplace.

Before filtering, the channel table exposed ₹1,502,572,610 for the blank promotion channel and ₹129,516,913 Web, ₹123,847,218 Mobile App, ₹123,687,625 Store, and ₹119,282,658 Marketplace. The four named channels sum to ₹496,334,414, approximately 24.83% of the previously validated ₹1,998,907,024 curated Net Sales measure. This is attributed sales by promotion reference, **not** causal lift or incremental revenue. The sales source covers 2023–2025, so this is a historical analysis rather than a current campaign recommendation.

The live report exported successfully as a **live-connected** PBIX; the embedded-data option was unavailable. `powerbi/sync_promotion_page.py` copied only the tenth page's JSON definition and three visual definitions into the checked-in PBIP. Local parsing confirmed ten ordered pages and 67 visuals. This validates definition parity, not rendering of the updated PBIP in Desktop. The Fabric service page did render in Viewing mode. Azure subsequently showed F2 **Paused** and a **Resume** button. Azure SQL serverless was not manually changed.

## Five-step transformation pipeline — 1 January 2027

Azure F2 `northstarfabricf2` was resumed and showed **Active**. In `pl_transform_northstar`, the `promotions_reference` notebook activity was linked on success after `budget_stage_and_promote` and bound to the live `07_promotions_reference` notebook. Fabric's **Validate** command reported no errors and the pipeline was saved. Manual run `c4ec5eec-7604-4822-945a-44b3d68854c7` ran from 7:49:47 PM to 7:59:51 PM local time and finished **Succeeded**. The monitor showed all five activities **Succeeded**: `silver_operational_stage` (2m12s), `operational_dq_gate` (2m25s), `gold_operational_stage` (2m36s), `budget_stage_and_promote` (1m51s), and `promotions_reference` (50s). The final notebook activity's output independently reported `runStatus: Succeeded` with no error.

After the run, the saved **Promotion Impact** report page rendered campaign bars and four channel columns. Their values remained Web ₹129,516,913, Mobile App ₹123,847,218, Store ₹123,687,625, and Marketplace ₹119,282,658. This is a report regression check for the promotion page, not a full report or model regression. The six-source Bronze pipeline and separate Blob promotion copy job were not included in this five-step run. That copy job still targets the `api` folder and its destination filename is source-controlled; the first copied file required a manual rename to `Files/api/promotions.json`. Thus the promotion data is reproducible from the current Lakehouse file, but the entire source-to-report flow is not yet unattended. No schedule, live REST call, or operational Gold promotion was added. The known 98 operational DQ rule violations remain unresolved. Azure subsequently showed the F2 capacity **Paused** with a **Resume** button. Azure SQL serverless was not manually changed.

## Six-step transformation and promotion copy — 2 January 2027

Azure F2 `northstarfabricf2` was resumed and showed **Active** for this work. The existing `cj_promotions_blob_to_lakehouse` copy job was added to `pl_transform_northstar` as `promotions_blob_copy`, on the success path between `budget_stage_and_promote` and `promotions_reference`. The job's connection was bound to the `NorthStar-Fabric-DEV` workspace. Fabric's **Validate** command reported no errors and the pipeline was saved. A manual standalone copy-job run first showed **Succeeded**, one file read and one written. It wrote `Files/api/data_028fdfff-26fa-41e9-8228-d85635f37f37_465be64d-5843-45f0-bfda-04676a619d23.json` (11 KB), leaving the earlier hand-renamed `promotions.json` in place.

The live `07_promotions_reference` notebook was updated to read the newest generated `data_*.json` file modified within the preceding 60 minutes, reject a tie on the newest modification time, and reject an empty or unexpectedly large file. It no longer reads the hand-renamed fixed filename. The source remains the static synthetic promotions payload in Azure Blob; this does **not** validate an HTTP API call. The notebook's shape, row-count, uniqueness, date, discount, and fact-code checks remain in place.

Manual pipeline run `a41a10ce-747f-4faa-9ef1-ac690fd7837f` finished **Succeeded**. All six success-linked activities showed **Succeeded**: `silver_operational_stage` (2m15s), `operational_dq_gate` (1m06s), `gold_operational_stage` (2m21s), `budget_stage_and_promote` (2m38s), `promotions_blob_copy` (35s), and `promotions_reference` (50s). The final notebook activity output separately reported `runStatus: Succeeded`, no error, and notebook run ID `1db8f78f-4fd3-44aa-b0e0-ed3ba473d5ba`. After refreshing the Lakehouse file view, `Files/api` showed three files, including the new generated `data_ee181e69-09d3-418d-8836-dfe8dadd2a47_309656bd-adcc-412b-878f-0d84d6b4c0b4.json` modified at 11:37:18 AM, ahead of the notebook start at 11:37:36 AM.

The saved **Promotion Impact** report was reopened and its visuals refreshed. The named campaign bars rendered; the channel chart remained Web ₹129,516,913, Mobile App ₹123,847,218, Store ₹123,687,625, and Marketplace ₹119,282,658. This is a targeted report regression check. The source JSON content was unchanged, so stable values were expected. The operational 98 DQ violations remain under review; the four operational serving tables were not promoted. Bronze ingestion is still a separate manual pipeline, and there is no production schedule or end-to-end trigger. Azure SQL serverless was not manually changed. Azure subsequently showed F2 `northstarfabricf2` **Paused** with a **Resume** button.

## First complete manual orchestration run — 2 January 2027

The F2 capacity was resumed and verified **Active**. In `NorthStar-Fabric-DEV`, `pl_orchestrate_northstar` was created with two Fabric **Invoke Pipeline** activities: `bronze_ingest` invokes `pl_ingest_northstar` and waits for completion; its **Succeeded** output leads to `transform_and_publish`, which invokes `pl_transform_northstar` and waits for completion. Both use the `FabricDataPipelines FabricUser` connection and the same workspace. Pipeline validation found **no errors**, and the save succeeded. The exported template confirms the success dependency and both child pipeline IDs; all three live pipeline definitions were exported to `fabric/pipelines/` as JSON templates without credentials.

Manual parent run `9015f736-0e6f-4886-a7b0-a52324c7779a` finished **Succeeded**. Its two activities both showed **Succeeded**: `bronze_ingest` (1m26s) and `transform_and_publish` (9m38s). The Bronze child run `9e4929d7-ab69-40de-b2c4-188a14be6703` finished **Succeeded** from 9:14:45 PM to 9:15:57 PM local time. Each of its six activities showed **Succeeded** and the individual outputs showed no errors:

| Bronze activity | Rows read | Rows copied |
|---|---:|---:|
| Blob customers | 15,000 | 15,000 |
| Blob sales | 60,000 | 60,000 |
| Azure SQL inventory | 7,500 | 7,500 |
| Azure SQL purchase orders | 5,000 | 5,000 |
| Local SQL Server shipments | 15,000 | 15,000 |
| Local Excel monthly budget | 1,920 | 1,920 |

These outputs total **104,420** Bronze rows copied. The transform child run `bd650f01-cd04-4d9c-b356-338b65c64dc2` finished **Succeeded** from 9:16:05 PM to 9:25:16 PM local time. All six activities showed **Succeeded**: `silver_operational_stage` (2m22s), `operational_dq_gate` (2m07s), `gold_operational_stage` (2m06s), `budget_stage_and_promote` (1m05s), `promotions_blob_copy` (35s), and `promotions_reference` (50s). This validates sequential execution and child success, not resolution of the 98 known operational rule violations or promotion of those four staged operational tables.

After the run, the service report's **Promotion Impact** page rendered campaign and channel charts; **2026 Budget Plan** rendered four KPI cards (₹5.70bn revenue, ₹269.19m freight, ₹1.71bn gross profit, 29.95% margin) and its two charts; **Sales Performance** rendered five KPI cards (2.00bn sales, 33.90% margin, 168K net units, 60K lines, 677.58M gross margin) and both charts. This is a targeted report regression, not a full page-by-page or Desktop test. The source snapshot remains historical and the promotions payload remains a static API simulation. No recurring schedule was configured. Azure subsequently showed F2 `northstarfabricf2` **Paused** with a **Resume** button; Azure SQL serverless settings were not changed.
