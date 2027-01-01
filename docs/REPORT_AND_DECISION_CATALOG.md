# Report Visual and Decision Catalog

As of 1 January 2027, the live Fabric report and checked-in PBIP both have ten pages. The report uses explicit DAX measures. The updated ten-page PBIP has not yet been checked in Desktop.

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
5. Use Forecast & Detail to inspect purchasing trends; do not use its native short-range forecast as a validated annual plan.
6. Use Sales Performance to compare revenue, margin, units, and channel contribution.
7. Use Business Insights to compare supplier concentration, channel contribution, channel mix, and profitability.
8. Use Sales Forecast Review to inspect the historical annual forecast method and its dated training window.
9. Use Promotion Impact to compare attributed sales across named campaigns and promotion channels.
10. Retain the same date context when comparing pages.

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

The live report was saved in `NorthStar-Fabric-DEV` and the seven visuals were mirrored in the checked-in PBIP definition. The live line chart has a native forecast switch on with a 12-month setting, but its visible plotted forecast still ends on 7 January 2026. The separate validated monthly forecast is shown on the Sales Forecast Review page. The PBIP mirror of this Sales Performance page does not include the native forecast configuration.

Primary decision: assess whether channel revenue is balanced and whether sales growth is being achieved at an acceptable gross margin.

## 7. Business Insights — live Fabric report

| Visual | Fields or measure | Decision supported |
|---|---|---|
| Treemap | SupplierName, Ordered Value | See procurement value concentration across ten suppliers |
| Waterfall | Channel, Net Sales | See each channel's contribution to total sales |
| 100% stacked column | Year, Channel, Net Sales | Compare channel share over 2023–2025 |
| Scatter | Channel, Net Sales, Gross Margin %, Net Units Sold (bubble size) | Compare channel scale, profitability, and demand together |

The page was saved and opened in Viewing mode on 29 December 2026. The visible waterfall total was ₹1,998,907,024 and its four channel values matched the prior DAX acceptance query. These four charts extend the report's visual range beyond cards, bar/column, line, donut, table, matrix, and slicer. Chart selection follows the business question; a map, gauge, or funnel would need suitable geography, targets, or stage data. The service-exported report copy is `powerbi/NorthStar_Fabric_Report_Service_2026-12-29.pbix` and connects live to the online model. The new page's report-definition JSON was copied to the PBIP using `powerbi/sync_business_insights_page.py` and validated as seven pages and 53 visuals. Desktop rendering of the updated PBIP is still to be verified.

Primary decision: investigate the least profitable sales channel, test whether its volume justifies its margin, and review suppliers with concentrated purchase-order value.

## 8. Sales Forecast Review — historical method exercise

| Visual | Fields or measure | Decision supported |
|---|---|---|
| Line chart | MonthStart, Actual Sales (Monthly) INR, Forecast Sales INR | See seasonality and the handoff from complete-month actuals to the 12-month forecast |
| Text note | Source cutoff, training cutoff, forecast horizon | Prevent the dated forecast from being mistaken for a current operating plan |

The live page was saved on 29 December 2026. It displays actual monthly values from January 2023 through November 2025 and forecast values from December 2025 through November 2026. The source data ends on 28 December 2025. Its forecast period is already historical as of late December 2026, so a source refresh and retraining are required before a forward business decision. Both plotted values are explicit DAX measures. The live-connected service export is `powerbi/NorthStar_Fabric_Report_Service_2026-12-29_Forecast.pbix`; `powerbi/sync_forecast_page.py` copied the saved page into the PBIP definition.

Primary decision: assess whether the simple seasonal baseline is suitable for further validation. Do not use its dated numbers for current stock or revenue targets.

## 9. 2026 Budget Plan — planning targets

| Visual | Fields or measure | Decision supported |
|---|---|---|
| Four KPI cards | Budget Revenue INR, Budget Freight INR, Budget Gross Profit Target INR, Budget Gross Margin Target % | See annual revenue, freight, gross profit, and weighted margin targets |
| Line chart | Month, Budget Revenue INR | Identify months requiring higher planned revenue capacity |
| Clustered bar | Region, Budget Revenue INR | Compare regional revenue targets |
| Text note | Budget period and actual-sales cutoff | Prevent an invalid actual-versus-budget comparison |

The live page was saved and reopened in Viewing mode on 30 December 2026, then checked again after the 31 December transformation pipeline run. Its four KPI cards and two charts rendered after the gross profit format correction and report-field rebind. The budget covers January–December 2026; actual sales in the model end 28 December 2025. No actual-versus-budget variance is shown. `StoreID=ALL` identifies the aggregate planning scope. The page definition was copied from a live-connected service export into the PBIP. The export also contains an empty text box that displays no content. The PBIP opened in Desktop with nine pages and both budget charts rendered, but the four KPI cards were blank in the observed Desktop session; this remains a validation issue.

Primary decision: review the size and timing of 2026 revenue and margin targets and compare regional planning allocations. Reconcile the plan to current actuals only after a suitable 2026 actual-sales source is available.

## 10. Promotion Impact — historical attributed sales

| Visual | Fields or measure | Decision supported |
|---|---|---|
| Clustered bar | PromotionName, Net Sales | Compare sales attributed to named campaigns |
| Clustered column | Promotion Channel, Net Sales | Compare Web, Mobile App, Store, and Marketplace promotion channels |
| Text note | Page scope | Explain that unassigned sales are excluded from both charts |

Both charts use the explicit `Net Sales` measure and exclude blank promotion dimension values at the visual level. In the saved service view, the four named channels summed to ₹496.33m versus ₹1,502.57m with no promotion assignment. This measures attribution in the 2023–2025 synthetic history, not the causal effect of a promotion. The page was saved and verified in Viewing mode; its three definition files were copied from a live-connected export into the PBIP. Desktop rendering of this tenth page remains unverified.

Primary decision: identify campaigns and promotion channels worth a deeper margin and cost review. A campaign return-on-investment decision would also need campaign spend and a credible baseline.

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
