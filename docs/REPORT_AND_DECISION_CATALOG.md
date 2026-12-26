# Report Visual and Decision Catalog

The PBIP report contains six pages and 49 visuals. All numeric values use explicit DAX measures. The sixth page was added on 26 December 2026.

## 1. Executive Overview

| Visual | Fields or measure | Decision supported |
|---|---|---|
| KPI card | Ordered Value | Scale of procurement commitments |
| KPI card | Available Stock Value | Capital represented by available stock |
| KPI card | Freight Cost | Logistics cost exposure |
| KPI card | Total Ordered Qty | Procurement volume |
| Clustered bar | InventoryStatus, Available Stock Value | Identify value concentrated in healthy, reorder, or stockout categories |
| Line chart | CalendarDate, Ordered Value | Detect trend and seasonality |
| Relative-date slicer | CalendarDate | Control the reporting period |
| Logo visual | NorthStar Logo SVG | Consistent branding |

Primary decision: decide whether the current priority is supplier/procurement intervention, inventory rebalancing, or freight-cost control.

## 2. Inventory & Procurement

| Visual | Fields or measure | Decision supported |
|---|---|---|
| KPI card | PO Fill Rate % | Measure quantity fulfillment |
| KPI card | Total Available Qty | Current available units |
| KPI card | Stock Availability % | Availability relative to on-hand stock |
| KPI card | Open Purchase Orders | Procurement backlog |
| Clustered column | InventoryStatus with On Hand, Available, Reserved Qty | Compare inventory components by status |
| Clustered bar | SupplierName, Ordered Value | Identify high-value suppliers |
| Donut chart | POStatus, Ordered Value | Understand value tied to each PO status |
| Relative-date slicer | CalendarDate | Period analysis |
| Logo visual | NorthStar Logo SVG | Branding |

Primary decision: expedite open POs, rebalance stock, and challenge suppliers that combine high ordered value with low fill rate.

## 3. Logistics Performance

| Visual | Fields or measure | Decision supported |
|---|---|---|
| KPI card | Total Shipments | Shipment workload |
| KPI card | On-Time Delivery % | Delivery reliability |
| KPI card | Average Transit Days | Speed of execution |
| KPI card | Return Rate % | Reverse-logistics risk |
| Donut chart | ShipmentStatus, Total Shipments | Operational shipment-state mix |
| Clustered bar | Carrier, Freight Cost | Carrier cost comparison |
| Line chart | CalendarDate, Total Shipments | Shipment trend and capacity needs |
| Relative-date slicer | CalendarDate | Period analysis |
| Logo visual | NorthStar Logo SVG | Branding |

Primary decision: identify carriers or time periods with high freight cost, slow transit, low on-time performance, or elevated returns.

## 4. Forecast & Detail

| Visual | Fields or measure | Decision supported |
|---|---|---|
| KPI card | Ordered Value YoY % | Direction and size of year-over-year change |
| KPI card | Total Ordered Qty | Quantity planning |
| KPI card | Total Purchase Orders | Workload and transaction volume |
| Native forecast line | CalendarDate, Ordered Value | Short-term procurement forecast |
| Trend comparison line | CalendarDate, Ordered Value Rolling 12M, Ordered Value Previous Year | Momentum and prior-year comparison |
| Matrix | MonthName, Ordered Value, Ordered Value YoY % | Monthly detail and variance |
| Relative-date slicer | CalendarDate | Period analysis |
| Logo visual | NorthStar Logo SVG | Branding |

The native forecast currently uses 10 periods of 7 days at 95% confidence. It must be changed to 12 monthly periods or 365 daily periods to meet the one-year requirement.

Primary decision: set purchasing and inventory plans using recent trend, YoY movement, rolling twelve-month performance, and the forecast interval.

## 5. Supplier Performance

| Visual | Fields or measure | Decision supported |
|---|---|---|
| KPI card | Ordered Value | Supplier spend/value exposure |
| KPI card | Total Purchase Orders | Supplier workload |
| KPI card | Open Purchase Orders | Backlog |
| KPI card | PO Fill Rate % | Fulfillment quality |
| Clustered bar | SupplierName, Ordered Value | Supplier ranking by value |
| Matrix | SupplierName, Total POs, Ordered Value, PO Fill Rate % | Multi-metric supplier scorecard |
| Relative-date slicer | CalendarDate | Period analysis |
| Logo visual | NorthStar Logo SVG | Branding |

Primary decision: classify strategic suppliers, place low-performing suppliers on corrective-action plans, and redistribute orders when service and value justify it.

## Cross-page insight workflow

1. Start on Executive Overview to identify the largest exception.
2. Use Inventory & Procurement when availability, reorder, fill rate, or open-PO indicators are weak.
3. Use Logistics Performance when delivery, transit, returns, or freight cost are weak.
4. Use Supplier Performance to identify accountable suppliers and value exposure.
5. Use Forecast & Detail to set forward purchasing and capacity actions.
6. Use Sales Performance to compare revenue, margin, units, and channel contribution.
7. Retain the same date context when comparing pages.

## 6. Sales Performance

| Visual | Fields or measure | Decision supported |
|---|---|---|
| KPI card | Net Sales | Total retail revenue after returns and adjustments |
| KPI card | Gross Margin % | Profitability of the sales mix |
| KPI card | Net Units Sold | Net demand after returns |
| KPI card | Sales Lines | Transaction volume |
| KPI card | Gross Margin INR | Absolute gross profit contribution |
| Line chart | CalendarDate, Net Sales | Daily sales pattern across 2023–2025 |
| Clustered bar | Channel, Net Sales | Compare Store, Web, Marketplace, and Mobile App |

The live report was saved in `NorthStar-Fabric-DEV` and the seven visuals were mirrored in the checked-in PBIP definition. The live line chart has a native forecast switch on with a 12-month setting, but its visible plotted forecast still ends on 7 January 2026. A validated one-year forecast remains open. The PBIP mirror does not include the native forecast configuration.

Primary decision: assess whether channel revenue is balanced and whether sales growth is being achieved at an acceptable gross margin.

## Decision thresholds to agree with the business

The report intentionally calculates measures but does not invent contractual thresholds. Before production, business owners should approve:

- Target PO fill rate
- Target on-time receipt rate
- Target on-time delivery rate
- Maximum return rate
- Carrier cost-per-shipment threshold
- Reorder and stockout alert rules
- Forecast confidence and acceptable variance

Conditional formatting and exception alerts should be added only after these thresholds are approved.
