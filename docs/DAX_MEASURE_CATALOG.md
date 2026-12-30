# DAX Measure Catalog

The original model catalog contained 55 explicit measures; later sales, forecast, and budget additions are recorded below. The formulas describe implemented business logic at a maintainable reference level. A complete current inventory should be exported from the Fabric model through TMDL/XMLA when the Fabric identity has the required access.

## Customer profile: 3 measures

| Measure | Logic |
|---|---|
| Total Customers | Distinct count of CustomerID |
| Marketing Consent Customers | Customers filtered to consent flag = 1 |
| Marketing Consent Rate % | Marketing Consent Customers divided by Total Customers |

## Inventory: 14 measures

| Folder | Measure | Logic |
|---|---|---|
| Core | Inventory Snapshot Rows | Count rows in inventory snapshot |
| Core | Total Available Qty | Sum AvailableQty |
| Core | Total On Hand Qty | Sum OnHandQty |
| Core | Total Reorder Point Qty | Sum ReorderPoint |
| Core | Total Reserved Qty | Sum ReservedQty |
| Health | Healthy Inventory Rows | Count rows classified Healthy |
| Health | Products Below Reorder | Distinct products or rows where availability is below reorder point, per model context |
| Health | Reorder Gap Qty | Sum positive difference between ReorderPoint and AvailableQty |
| Health | Reorder Inventory Rows | Count rows classified Reorder |
| Health | Stock Availability % | Total Available Qty divided by Total On Hand Qty |
| Health | Stockout Inventory Rows | Count rows classified Stockout |
| Value | Available Stock Value | Sum AvailableStockValueINR |
| Value | Average Inventory Unit Cost | Average UnitCostINR |
| Value | Inventory Value per Available Unit | Available Stock Value divided by Total Available Qty |

## Procurement and branding: 22 measures

| Folder | Measure | Logic |
|---|---|---|
| Branding | NorthStar Logo SVG | SVG data URL used as the report logo |
| Core | Open Purchase Orders | Count purchase orders with open status |
| Core | Received Purchase Orders | Count purchase orders with received status |
| Core | Total Ordered Qty | Sum OrderQty |
| Core | Total Outstanding Qty | Sum OutstandingQty |
| Core | Total Purchase Orders | Distinct count PurchaseOrderID |
| Core | Total Received Qty | Sum ReceivedQty |
| Role-Playing Dates | Purchase Orders by Expected Date | Total POs evaluated through ExpectedDateKey relationship |
| Role-Playing Dates | Received Value by Received Date | Received Value evaluated through ReceivedDateKey relationship |
| Service | Average Receipt Lead Time Days | Average ReceiptLeadTimeDays |
| Service | On-Time Receipt % | On-Time Receipt POs divided by received/eligible POs |
| Service | On-Time Receipt POs | Sum or count OnTimeReceiptFlag |
| Service | PO Fill Rate % | Total Received Qty divided by Total Ordered Qty |
| Time Intelligence | Ordered Value Previous Year | Ordered Value in the comparable prior-year date context |
| Time Intelligence | Ordered Value Rolling 12M | Ordered Value across the trailing twelve months |
| Time Intelligence | Ordered Value YoY % | YoY change divided by previous-year value |
| Time Intelligence | Ordered Value YoY Change | Ordered Value minus Ordered Value Previous Year |
| Time Intelligence | Ordered Value YTD | Ordered Value from year start through current context |
| Value | Average PO Unit Cost | Ordered Value divided by Total Ordered Qty or weighted average cost |
| Value | Ordered Value | Sum OrderedValueINR |
| Value | Outstanding Value | Sum outstanding quantity multiplied by unit cost, or prepared OutstandingValue |
| Value | Received Value | Sum ReceivedValueINR |

## Logistics: 16 measures

| Folder | Measure | Logic |
|---|---|---|
| Core | Delivered Shipments | Count shipments with delivered status |
| Core | In Transit Shipments | Count shipments with in-transit status |
| Core | Total Shipments | Distinct count ShipmentID |
| Cost | Average Freight Cost per Delivered Shipment | Freight cost divided by delivered shipments |
| Cost | Average Freight Cost per Shipment | Freight cost divided by total shipments |
| Cost | Freight Cost | Sum FreightCostINR |
| Role-Playing Dates | Delivered Shipments by Delivered Date | Delivered Shipments through DeliveredDateKey relationship |
| Role-Playing Dates | Freight Cost by Delivered Date | Freight Cost through DeliveredDateKey relationship |
| Service | Average Transit Days | Average TransitDays for eligible shipments |
| Service | Late Deliveries | Count eligible delivered shipments not on time |
| Service | On-Time Deliveries | Sum/count OnTimeDeliveryFlag |
| Service | On-Time Delivery % | On-Time Deliveries divided by eligible delivered shipments |
| Service | Return Rate % | Returned Shipments divided by Total Shipments |
| Service | Returned Shipments | Sum/count ReturnFlag |
| Time Intelligence | Freight Cost Rolling 12M | Freight Cost across the trailing twelve months |
| Time Intelligence | Freight Cost YTD | Freight Cost from year start through current context |

## Representative DAX patterns

```DAX
Total Purchase Orders =
DISTINCTCOUNT ( fact_purchase_orders[PurchaseOrderID] )

Ordered Value =
SUM ( fact_purchase_orders[OrderedValueINR] )

PO Fill Rate % =
DIVIDE ( [Total Received Qty], [Total Ordered Qty] )

Stock Availability % =
DIVIDE ( [Total Available Qty], [Total On Hand Qty] )

On-Time Delivery % =
DIVIDE ( [On-Time Deliveries], [Delivered Shipments] )

Ordered Value Rolling 12M =
CALCULATE (
    [Ordered Value],
    DATESINPERIOD ( dim_date[CalendarDate], MAX ( dim_date[CalendarDate] ), -12, MONTH )
)

Purchase Orders by Expected Date =
CALCULATE (
    [Total Purchase Orders],
    USERELATIONSHIP ( dim_date[DateKey], fact_purchase_orders[ExpectedDateKey] )
)
```

`DIVIDE` is preferred over the `/` operator for ratio measures because it handles zero or blank denominators safely. Role-playing-date measures use `USERELATIONSHIP` so the active OrderDate or ShipDate relationship remains the default.

## Sales addition — 25 December 2026

Five explicit measures were added to `fact_sales`. Returns have negative quantity and are included in the signed totals.

```DAX
Net Sales = SUM ( fact_sales[NetSalesINR] )

Sales Lines = COUNTROWS ( fact_sales )

Net Units Sold = SUM ( fact_sales[Quantity] )

Gross Margin INR =
SUMX (
    fact_sales,
    fact_sales[NetSalesINR] - fact_sales[Quantity] * fact_sales[UnitCostINR]
)

Gross Margin % = DIVIDE ( [Gross Margin INR], [Net Sales] )
```

`Gross Margin %` is displayed as a percentage in the model. A live DAX query validated 59,924 sales lines, ₹1,998,907,024 net sales, 168,131 net units, and ₹677,580,389 gross margin. These figures exclude 48 lines without a matching product dimension record; resolve the mapping before using the figures as final business KPIs.

## Forecast review addition — 29 December 2026

Two explicit measures were added to `sales_forecast_12m` for the historical forecast review page:

```DAX
Actual Sales (Monthly) INR =
CALCULATE (
    SUM ( 'sales_forecast_12m'[NetSalesINR] ),
    'sales_forecast_12m'[SeriesType] = "Actual"
)

Forecast Sales INR =
CALCULATE (
    SUM ( 'sales_forecast_12m'[NetSalesINR] ),
    'sales_forecast_12m'[SeriesType] = "Forecast"
)
```

`sales_forecast_12m[MonthStart]` is related to `dim_date[CalendarDate]`. The measures were selected directly in the report visual; no implicit numeric measure was used. The forecast horizon is December 2025–November 2026 and is historical as of late December 2026.

## 2026 monthly budget addition — 30 December 2026

Four explicit measures were added to the Direct Lake model and validated against 1,920 serving Gold budget rows:

```DAX
Budget Revenue INR = SUM(fact_monthly_budget[RevenueBudgetINR])

Budget Freight INR = SUM(fact_monthly_budget[FreightBudgetINR])

Budget Gross Profit Target INR =
    SUMX(fact_monthly_budget,
         fact_monthly_budget[RevenueBudgetINR] * fact_monthly_budget[GrossMarginPctTarget])

Budget Gross Margin Target % =
    DIVIDE([Budget Gross Profit Target INR], [Budget Revenue INR])
```

The margin target is revenue-weighted. The gross profit target measure is displayed as a decimal number with `INR` in its name, avoiding a false dollar currency symbol; the margin target is formatted as a percentage. The four measures currently have `dim_customer` as their model home table because moving them to `fact_monthly_budget` broke the already-saved report visual bindings. Their formulas use only the budget fact. Move them in a controlled report rebinding pass, then rerun all six budget visuals.
