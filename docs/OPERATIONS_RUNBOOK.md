# Operations Runbook

## Start a working session

1. In Azure, open the Fabric capacity `northstarfabricf2`.
2. Resume the F2 capacity and wait until its status is **Active**.
3. Open `NorthStar-Fabric-DEV` in Microsoft Fabric.
4. Confirm that the standard on-premises data gateway is online before using local SQL Server or folder sources.
5. Azure SQL is serverless; the first query can take longer while the database resumes.

## Refresh and validate

**Current project gate (2 January 2027):** The first manual run of `pl_orchestrate_northstar` successfully invoked the six-source Bronze pipeline and then the six-step transformation pipeline on success. The promotion Blob copy job is included immediately before the promotion notebook; the notebook requires a fresh generated `data_*.json` in `Files/api`. The budget is in serving Gold and the Direct Lake model. The four operational Silver/Gold stage tables still have 98 rule violations across 76 source records, so they have not replaced their serving tables. No recurring schedule, failure-recovery test, or live REST endpoint has been validated. See `VALIDATION_RESULTS.md` for parent and child run IDs, row counts, and report checks.

1. Run `pl_orchestrate_northstar` manually when the six Bronze sources need a new snapshot. It invokes `pl_ingest_northstar`, waits for success, then invokes `pl_transform_northstar`. Confirm all six Bronze row counts and gateway availability in the child run.
2. Check the transform child activities: operational Silver stage → DQ gate → operational Gold stage → budget stage and promotion → promotion Blob copy → promotion notebook. The final notebook must follow the copy within one hour.
3. Review the operational DQ exceptions and staged Gold counts. Do not promote the four operational serving tables until the 98 rule violations have an agreed treatment.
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
