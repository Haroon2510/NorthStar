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
