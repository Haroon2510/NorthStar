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
3. Data Factory pipelines loaded the sources into a Bronze Lakehouse landing area.
4. Silver-layer transformations standardized types, dates, keys, null handling, and business-quality rules.
5. Gold-layer tables were organized for analytics with conformed dimensions and three fact areas: inventory, purchase orders, and shipments.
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

The portfolio/training scope is complete: ingestion architecture, medallion layers, semantic model, explicit measures, security demonstrations, branded report, validation, PBIP packaging, and operational cost controls are in place. Production hardening items are documented as deployment recommendations rather than unfinished portfolio deliverables.
