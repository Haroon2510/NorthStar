# NorthStar completion roadmap status

Checked against the December 14 roadmap and live Fabric work on 29 December 2026. The roadmap is a task list, not proof that a feature is deployed. See `VALIDATION_RESULTS.md` for measured outcomes.

| Roadmap task | Current state | Next acceptance check |
|---|---|---|
| 1. Silver transformation | **In progress:** live sales transformation and four operational Silver staging transformations run successfully | Review 98 operational exceptions, promote staged tables, verify report totals |
| 2. DQ and reconciliation | **In progress:** operational exceptions, reconciliation, summary, quarantine, and run history are live | Add financial control totals and failure-path tests |
| 3. Gold automation | **In progress:** live operational Gold staging notebook rebuilt four tables with exact row parity and matching numeric controls | Add a guarded promotion step after reviewing 98 Silver violations; regress the Direct Lake model and report |
| 4. Incremental ingestion | **Pending** | Watermark extraction, Delta merge, ties, late changes, and rerun test |
| 5. Pipeline orchestration and schedule | **In progress:** `pl_transform_northstar` validated and its first manual Silver staging → DQ → Gold staging run succeeded | Connect Bronze ingestion and freshness, test reruns and failure recovery, then decide on a schedule |
| 6. Sales fact | **Complete:** `gold.fact_sales` has 59,924 rows in Direct Lake model | Retest after any upstream promotion |
| 7. Promotions API | **Pending:** mock JSON/OpenAPI assets exist | Simulated API ingestion, normalization, and promotion mapping |
| 8. Security | **In progress:** static RLS and OLS validated | Dynamic RLS identity mapping; SQL masking only if using a suitable HR table |
| 9. One-year forecast | **In progress:** `gold.sales_forecast_12m` contains 12 validated monthly values beyond the last complete sales month | Add the forecast table to the model/report; assess the stale source date before using it for current planning |
| 10. Git and deployment | **In progress:** PBIP and notebook source are in GitHub | Connect Fabric workspace Git, establish test workspace, verify deployment |
| 11. App and governance | **Pending** | Create controlled app audience, classification, promotion, and lineage review |
| 12. Final validation | **In progress:** source, model, DAX, and operational DQ checks exist | Full rerun, incremental, failure recovery, security, performance, and cost checks |

The four operational Silver tables used by the report were populated before these notebooks. The new notebooks write to separate `silver.stage_*` and `gold.stage_*` tables to avoid changing report outputs until the 98 flagged violations are reviewed. No production schedule or app release has been claimed. The earlier overall completion estimate of about 83% is not recalculated from this task list.
