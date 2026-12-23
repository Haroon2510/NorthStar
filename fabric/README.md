# NorthStar Fabric artifacts

The live notebook `nb_northstar_lakehouse_audit` is attached to `lh_northstar` in the `NorthStar-Fabric-DEV` workspace. Its exported `.ipynb` and `.py` files belong in `notebooks/`. It inventories the existing Bronze, Silver, and Gold tables, reconciles the four operational sources, checks Gold keys, and repairs the historical date dimension gap. The repair appends only missing calendar keys, so a repeat run does not append duplicates.

On 23 December 2026, the live Lakehouse contained four Bronze tables, four Silver tables, and eight Gold tables. The four operational Bronze-to-Silver row counts and key uniqueness checks passed. The first Gold check found 4,915 shipments dated in 2023 without a matching `dim_date` row. The notebook appended 365 missing 2023 dates; a subsequent check found zero orphan shipment dates and zero duplicate date keys. The date dimension now contains 1,826 rows.

`notebooks/01_bronze_to_silver.py` is a **local prototype only**. It has not been deployed or run. It writes new `slv_*` tables that are not the existing Silver tables used by Gold; do not run it against the live Lakehouse until its target mappings and incremental behavior are redesigned.

The Blob sales partitions and Excel source are not yet visible as Bronze tables. No sales fact or API promotion table is present in the audited Lakehouse. The existing Silver and Gold transformations still need reproducible, scheduled notebook or pipeline steps.

`validation/audit_sales_source.py` audits the 36 prepared monthly sales CSVs locally before upload. It prints aggregate counts and quality exceptions without writing source data. On 23 December 2026, it confirmed 60,000 rows across 36 partitions, 28 duplicate SalesLineID rows, 60 blank CustomerID values, 41 Channel values with surrounding spaces, and 31 negative quantities. The raw net-sales sum is ₹2,001,657,449; it is **not** a curated sales KPI because duplicates and returns remain in the source.

The script also accepts `--combined-output` to create one upload-ready CSV outside the partitioned sales tree. A 60,000-row copy named `sales_all_2023_2025.csv` was prepared in the original local `02_azure_blob` source folder. Upload **either** that file to `northstar-raw/sales/` **or** the 36 partitioned files, never both, because the copy activity reads the `sales` folder recursively. The combined file is a practical ingestion fallback; the original year/month files remain the preferred partitioning exercise.

Do not commit source datasets, HR salary or National ID data, connection secrets, or gateway recovery keys.
