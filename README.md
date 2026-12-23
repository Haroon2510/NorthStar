# NorthStar Retail — Microsoft Fabric Analytics

An end-to-end Microsoft Fabric and Power BI portfolio project for retail inventory, procurement, logistics, supplier performance, and forecasting.

## Solution architecture

```text
Excel + Azure Blob + Azure SQL + on-prem SQL Server + optional REST API
                              ↓
                    Fabric Data Factory pipelines
                              ↓
              Bronze Lakehouse → Silver → Gold
                              ↓
         Direct Lake semantic model (star schema)
                              ↓
       Power BI report, security roles, and operations
```

## Implemented deliverables

- Five-source ingestion design, saved source connections, a six-activity Bronze pipeline, and an on-premises data gateway
- Existing Bronze, Silver, and Gold Lakehouse tables, plus a live Fabric audit notebook that checks counts, keys, and model relationships
- Gold semantic model with 8 tables, 13 relationships, and 55 explicit DAX measures
- Five-page Power BI report: Executive Overview, Inventory & Procurement, Logistics Performance, Forecast & Detail, and Supplier Performance
- NorthStar Retail branding, logo, and custom professional theme
- Static supplier RLS demonstration and customer-table OLS validation
- Live-connected PBIP report package for source control
- Operational cost control for Fabric F2 and Azure SQL serverless

The live notebook placeholder was replaced on 23 December 2026. The transformation and orchestration backlog, optional API, forecast extension, and app/governance work are still tracked in `docs/END_TO_END_PROJECT_HANDBOOK.md` and the current validation addendum in `docs/VALIDATION_RESULTS.md`.

## Validated model totals

| Metric | Result |
|---|---:|
| Customers | 15,000 |
| Products | 250 |
| Stores | 30 |
| Suppliers | 10 |
| Inventory rows | 7,500 |
| Purchase orders | 5,000 |
| Shipments | 15,000 |
| Ordered value | ₹5,608,561,184 |
| Available stock value | ₹6,437,969,775 |
| Freight cost | ₹21,474,790 |
| On-time delivery | 33.49% |
| PO fill rate | 77.25% |

## Repository contents

- `powerbi/` — source-controllable PBIP report definitions (local settings excluded)
- `docs/END_TO_END_PROJECT_HANDBOOK.md` — complete source-to-report implementation record, verified gaps, refresh, governance, and operations
- `docs/DAX_MEASURE_CATALOG.md` — catalog of all 55 explicit measures and representative DAX patterns
- `docs/REPORT_AND_DECISION_CATALOG.md` — all report visuals, KPIs, slicers, and business decisions
- `docs/PROJECT_COMPLETION.md` — scope, architecture, implementation, and business impact
- `docs/VALIDATION_RESULTS.md` — semantic-model and security acceptance results
- `docs/OPERATIONS_RUNBOOK.md` — safe start, refresh, validation, and shutdown procedure

Raw datasets, credentials, gateway recovery keys, and connection secrets are intentionally excluded from this public repository.
