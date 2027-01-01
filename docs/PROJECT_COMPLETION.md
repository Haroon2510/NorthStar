# NorthStar Retail — Project Completion Record

## Business case

NorthStar Retail required a unified decision-support solution for inventory availability, purchase-order performance, supplier reliability, freight cost, shipment timeliness, and forward planning. The project consolidates operational data that originally lived in separate cloud, local, and file-based systems.

## Source landscape

| Source | Example content | Intended connectivity |
|---|---|---|
| Excel folder | Planning and HR/master reference data | Import |
| Azure Blob Storage | Customer dimension CSV | Import / Lakehouse ingestion |
| Azure SQL Database | Live inventory and supplier purchase orders | DirectQuery or pipeline ingestion |
| On-premises SQL Server | Shipment operations | DirectQuery through standard gateway or pipeline ingestion |
| REST API | Optional promotion/reference payloads | Pipeline/Web activity |

## Fabric implementation

1. Fabric workspace `NorthStar-Fabric-DEV` was assigned to the Central India F2 capacity.
2. Connections were created for Azure Blob, Azure SQL, local SQL Server through the on-premises gateway, and the local Excel folder.
3. Data Factory pipeline `pl_ingest_northstar` contains six copy/snapshot activities designed to load the sources into a Bronze Lakehouse landing area.
4. Existing Silver tables are populated. On 23 December 2026, `Notebook 1` was replaced with `nb_northstar_lakehouse_audit`, which validates Bronze, Silver, and Gold and repairs a missing calendar year. A reproducible Bronze-to-Silver-to-Gold transformation chain is still required before production orchestration is complete.
5. Gold-layer tables are available for analytics with conformed dimensions and three fact areas: inventory, purchase orders, and shipments.
6. A Direct Lake semantic model was built with 8 tables, 13 relationships, and 55 explicit DAX measures.
7. The report was designed with a NorthStar Retail logo, custom theme, date slicers, KPI cards, trend and comparison visuals, matrices, and forecast/detail analysis.

## Power BI report pages

1. **Executive Overview** — consolidated operational health and management KPIs.
2. **Inventory & Procurement** — stock value, availability, purchasing, and store/product analysis.
3. **Logistics Performance** — shipment volume, freight cost, transit performance, and delivery timeliness.
4. **Forecast & Detail** — time-series trend, one-year forward view, and supporting detail.
5. **Supplier Performance** — ordered value, purchase-order volume, fill rate, and supplier ranking.

## Security and governance

- A supplier-scoped RLS role was validated with Aster Supply.
- An OLS role was validated by denying access to `dim_customer`.
- The public repository excludes credentials, gateway recovery keys, raw datasets, and local Power BI settings.
- Production rollout should bind Entra security groups to roles, add sensitivity labels, and replace the demonstration supplier role with a user-to-entity mapping table for dynamic RLS.

## Business impact

The solution creates a single view of procurement, inventory, and logistics performance. It enables management to identify weak suppliers, low fill-rate patterns, excess or unavailable stock, high freight cost, and on-time-delivery risk using consistent measures rather than disconnected operational extracts.

## Completion status

The semantic model, explicit measures, security demonstrations, branded report, validation, PBIP packaging, and operational cost controls are complete. The Lakehouse audit and calendar repair are also complete. The full evidence-based backlog is recorded in `END_TO_END_PROJECT_HANDBOOK.md`: reproducible Silver/Gold transformations, scheduled orchestration, one-year forecast extension, API ingestion, Power BI app publishing, sensitivity labels, and endorsement remain pending.

On 23 December 2026, the Azure `northstar-raw` container was checked directly. It contains `customers.csv` but no `sales/` folder. The 36 prepared monthly sales CSVs remain in the local project source folder. The Azure portal upload dialog supports an `Upload to folder` value of `sales`, but the Chrome browser extension did not pass the selected local files to the portal. Sales ingestion therefore remains pending; the `Copy_Blob_Sales_To_Bronze` pipeline activity is deactivated. The F2 capacity `northstarfabricf2` was confirmed **Paused** after the audit to control cost.

After the browser extension file setting was enabled, a second Azure portal upload attempt still did not open a file chooser. The source-side audit script in `fabric/validation/audit_sales_source.py` was then added and run successfully against the original 36 files. Azure Blob and Fabric were not changed by this second attempt. A local Microsoft Azure Storage library was briefly downloaded for a possible alternative upload route and removed after credential transfer proved unavailable; no storage key or raw data was added to the repository.

To make the remaining upload a single manual selection, the audit script created `02_azure_blob/sales_all_2023_2025.csv` inside the original local project folder. It contains the same 60,000 source rows. It is **not** in Azure Blob yet. Upload it to container `northstar-raw`, folder `sales` (without uploading the 36 originals as well), then activate and test the deactivated sales copy activity. The source-side audit does not substitute for Bronze/Silver/Gold validation after ingestion.

On 24 December 2026, Azure Blob still contained only `customers.csv`. The F2 capacity was resumed for live checks and confirmed paused afterward. Fabric pipeline validation passed only with the sales and Excel activities deactivated; Excel connection browsing and testing returned `Internal Server Error` while the local gateway service was running. A semantic-model Refresh operation completed its progress dialog without a visible error, but the calendar row count in the model has not been rechecked. See `VALIDATION_RESULTS.md` for the evidence and limits.

## Current position — 25 December 2026

The sales upload and Bronze copy are complete. A live Spark transformation now produces `silver.sales` (59,972 rows), `silver.sales_exceptions` (76 records), and `gold.fact_sales` (59,924 rows). The Gold sales fact is in the Direct Lake semantic model with four dimension relationships and five new explicit DAX measures. DAX acceptance queries returned 59,924 sales lines and ₹1,998,907,024 net sales and confirmed year filtering. The Fabric F2 capacity was paused after the work. See `VALIDATION_RESULTS.md` for the exact reconciliation and business rule limits.

Estimated overall completion is **about 83%**. The remaining work includes the Excel source connection, dependable Silver/Gold pipeline orchestration and schedule, a true one-year forecast, integrating the sales measures into the branded report, and production governance such as dynamic role mapping, labels, endorsement, and app release. This percentage is a planning estimate, not a Fabric-generated metric.

## Live continuation — 26 December 2026

The existing `NorthStar Fabric Report` was edited in `NorthStar-Fabric-DEV`. A sixth page, **Sales Performance**, was saved and verified in viewing mode. It has five KPI cards bound to explicit `fact_sales` measures (`Net Sales`, `Gross Margin %`, `Net Units Sold`, `Sales Lines`, and `Gross Margin INR`), a daily Net Sales line chart, and a Net Sales by Channel clustered bar chart. The observed unfiltered KPIs were 2.00bn net sales, 33.90% gross margin, 168K net units, 60K sales lines, and 677.58M gross margin INR; the exact DAX acceptance values remain in `VALIDATION_RESULTS.md`.

The line chart's native forecast was enabled and set to 12 months with a 95% confidence interval. The rendered forecast area was observed only through 7 January 2026, so the original one-year forecast requirement is **not yet validated**. The forecast needs a monthly grain or another explicit forecasting implementation and a date-range check before it can be presented as a business-ready annual projection.

The checked-in PBIP definition now mirrors the sixth page's seven sales visuals through `powerbi/sync_sales_page.py`; the native forecast setting is not mirrored there. F2 `northstarfabricf2` was resumed for the live authoring session and confirmed **Paused** in Azure afterward. Azure SQL was not resumed or changed in this session. The earlier 83% estimate has not been recalculated; the remaining material items are Excel ingestion, scheduled orchestration, annual forecast validation, and production governance.

## Operational Silver and data quality — 27 December 2026

The older December 14 roadmap was checked against the live workspace. Its missing sales fact, fifth-page report count, and 55-measure count were stale: the live solution already has `gold.fact_sales`, six report pages, and 60 explicit measures. The remaining roadmap items are tracked in `ROADMAP_STATUS.md`.

Fabric notebook `03_operational_silver` now reproduces operational Bronze-to-Silver preparation for customers, inventory, supplier purchase orders, and shipments. It trims text, normalizes dates and numeric types, chooses one row per business key by latest modification timestamp and a deterministic tie breaker, derives stock, receipt, and transit measures, and writes only `silver.stage_*` tables. It also writes `silver.dq_exceptions_operational_stage` and `silver.dq_reconciliation_operational_stage`. Existing report-serving Silver and Gold tables were not overwritten. The first run exposed a customer date parsing defect; the corrected `dd-MM-yyyy` and ISO parser was rerun successfully.

Fabric notebook `04_operational_dq` then checked reconciliation and published `silver.dq_summary_operational`, `silver.dq_quarantine_operational`, and `silver.dq_run_history_operational`. The successful run reported 42,500 staged rows and 98 known high-severity inventory and shipment rule violations. A temporary Spark concurrency limit on F2 was resolved by stopping the first notebook's completed session; the quality notebook then succeeded on the same F2 SKU. Both Spark sessions were stopped afterward, and Azure confirmed `northstarfabricf2` **Paused**. The quality exceptions require business review before promoting staged tables into the report-serving layer. The prior overall percentage estimate has not been recalculated.

## Simulated promotions integration — subsequent session

The user uploaded the original synthetic `promotions.json` to Azure Blob `northstar-raw/api/`. Fabric copy job `cj_promotions_blob_to_lakehouse` copied one file successfully to `lh_northstar/Files/api/`. Because the job wrote a generated filename, the destination file was manually renamed to `promotions.json`. Live notebook `07_promotions_reference` then validated the payload and sales-code coverage and published 48 rows to Bronze, Silver, and `gold.dim_promotion`. The Direct Lake model now has an active many-to-one relationship between `fact_sales[PromotionCode]` and `dim_promotion[PromotionCode]`. This completes the static reference-data path; a live REST call, repeatable naming, pipeline schedule, and promotion-specific report validation remain. A local aggregate source-control baseline was also captured for the future incremental-ingestion work. F2 was confirmed **Paused** after the session. See `VALIDATION_RESULTS.md` for observed counts and limits.

## Promotion report integration — 1 January 2027

The live report gained a tenth page, `Promotion Impact`, with two charts using the explicit `Net Sales` measure: named campaigns and promotion channels. Both exclude blank promotion dimension values. A note explains that the charts show attributed historical sales, not causal campaign lift. The saved page rendered in Fabric Viewing mode. A live-connected PBIX export supplied the page and three visual definition files for the source-controlled PBIP through `powerbi/sync_promotion_page.py`; local JSON checks passed, but the updated PBIP has not been reopened in Desktop. Azure F2 was resumed for this work and confirmed **Paused** afterward. The main remaining work is repeatable ingestion/orchestration, resolution of operational DQ exceptions, dynamic security and governance, and full report/Desktop regression validation.
