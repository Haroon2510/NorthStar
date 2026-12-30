# Operations Runbook

## Start a working session

1. In Azure, open the Fabric capacity `northstarfabricf2`.
2. Resume the F2 capacity and wait until its status is **Active**.
3. Open `NorthStar-Fabric-DEV` in Microsoft Fabric.
4. Confirm that the standard on-premises data gateway is online before using local SQL Server or folder sources.
5. Azure SQL is serverless; the first query can take longer while the database resumes.

## Refresh and validate

**Current project gate (30 December 2026):** All six Bronze copy activities, including the Excel monthly budget, completed successfully in a manual run. The budget was staged, promoted to `gold.fact_monthly_budget`, added to the Direct Lake model, and plotted on a dedicated report page. The four operational Silver/Gold stage tables still have 98 rule violations across 76 source records, so they have not replaced their serving tables. The Bronze and transformation pipelines remain separate manual runs; no production schedule or automatic end-to-end trigger has been validated.

1. Run the Bronze ingestion pipelines for the intended sources.
2. Run Silver transformations and review pipeline/notebook results.
3. Run Gold aggregations and confirm row counts.
4. Refresh or reopen the Direct Lake semantic model.
5. Validate representative totals before reviewing the report.
6. Test report slicers, page navigation, and at least one supplier-level cross-check.
7. For security changes, test both the intended role and a non-member scenario before assigning production users.

## Safe shutdown and cost control

1. Confirm that all authoring and validation work has been saved.
2. Allow active Fabric jobs to finish.
3. Pause `northstarfabricf2` in Azure.
4. Leave Azure SQL serverless auto-pause enabled; it will pause after its configured idle period.
5. Azure Storage cannot be paused. Keep only required files and lifecycle/archive old data when appropriate.

## Troubleshooting order

1. Capacity status and region
2. Workspace capacity assignment
3. Connection credentials and permissions
4. Gateway service and mapped data source
5. Source firewall/network access
6. Pipeline activity output
7. Lakehouse table schema and row counts
8. Semantic-model relationships and measure logic
9. Report filters, slicers, and role context

## Public-repository rule

Never commit passwords, storage keys, SAS tokens, SQL credentials, gateway recovery keys, raw customer/HR files, or `.pbi/localSettings.json`.
