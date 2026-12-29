# NorthStar Retail: auditable 12-month sales planning baseline.
# Attach lh_northstar. Writes only gold.sales_forecast_12m; does not alter the
# report-serving sales fact, semantic model, or existing forecast visual.
# Method: same calendar month one year earlier, scaled by the ratio of the
# latest 12 complete months to the preceding 12 complete months. The ratio is
# bounded to limit an extreme synthetic-data jump. This is a planning baseline,
# not a statistically calibrated confidence interval.

import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pyspark.sql import functions as F
from pyspark.sql.types import DateType, DecimalType, StringType, StructField, StructType


def month_shift(value, count):
    number = value.year * 12 + value.month - 1 + count
    return date(number // 12, number % 12 + 1, 1)


sales = spark.table("gold.fact_sales").select("OrderDateKey", "NetSalesINR")
assert sales.filter(F.col("OrderDateKey").isNull() | F.col("NetSalesINR").isNull()).count() == 0
sales = sales.withColumn("OrderDate", F.to_date(F.col("OrderDateKey").cast("string"), "yyyyMMdd"))
assert sales.filter(F.col("OrderDate").isNull()).count() == 0, "Invalid sales date key"
last_date = sales.agg(F.max("OrderDate")).first()[0]
assert last_date is not None, "No sales history"
last_month = date(last_date.year, last_date.month, 1)
last_complete = (last_month if last_date.day == calendar.monthrange(last_date.year, last_date.month)[1]
                 else month_shift(last_month, -1))

monthly = (sales.withColumn("MonthStart", F.trunc("OrderDate", "month"))
    .filter(F.col("MonthStart") <= F.lit(last_complete))
    .groupBy("MonthStart")
    .agg(F.sum(F.col("NetSalesINR").cast("decimal(28,2)")).alias("NetSalesINR")))
history = {row.MonthStart: Decimal(str(row.NetSalesINR)) for row in monthly.collect()}
assert len(history) >= 24, "Need at least 24 complete sales months"
assert all(month_shift(last_complete, -offset) in history for offset in range(24)), (
    "The most recent 24 complete months must be contiguous"
)

recent = sum(history[month_shift(last_complete, -offset)] for offset in range(12))
prior = sum(history[month_shift(last_complete, -offset)] for offset in range(12, 24))
assert prior > 0, "Prior-year sales total must be positive"
raw_growth = recent / prior
growth = max(Decimal("0.70"), min(Decimal("1.30"), raw_growth))

# Backtest a transparent seasonal-naive baseline over the last 12 months.
# This diagnostic does not validate the growth-adjusted future values.
backtest_error = sum(
    abs(history[month_shift(last_complete, -offset)] -
        history[month_shift(last_complete, -offset - 12)])
    for offset in range(12)
)
wape = backtest_error / sum(
    abs(history[month_shift(last_complete, -offset)]) for offset in range(12)
)

forecast_months = [month_shift(last_complete, offset) for offset in range(1, 13)]
forecast_values = []
for month in forecast_months:
    source_month = month_shift(month, -12)
    assert source_month in history, f"Missing seasonal reference {source_month}"
    estimate = (history[source_month] * growth).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    assert estimate >= 0, f"Negative forecast for {month}"
    forecast_values.append((month, estimate))

assert len(forecast_values) == 12
assert forecast_values[0][0] == month_shift(last_complete, 1)
assert forecast_values[-1][0] == month_shift(last_complete, 12)
assert len({row[0] for row in forecast_values}) == 12

schema = StructType([
    StructField("MonthStart", DateType(), False),
    StructField("SeriesType", StringType(), False),
    StructField("NetSalesINR", DecimalType(28, 2), False),
    StructField("Method", StringType(), False),
    StructField("TrainingThroughMonth", DateType(), False),
])
rows = ([(month, "Actual", amount, "Observed", last_complete)
         for month, amount in sorted(history.items())] +
        [(month, "Forecast", amount, "Seasonal prior year x bounded YoY growth", last_complete)
         for month, amount in forecast_values])
result = spark.createDataFrame(rows, schema).withColumn("GeneratedUTC", F.current_timestamp())
assert result.filter(F.col("SeriesType") == "Forecast").count() == 12
assert result.count() == len(history) + 12
(result.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable("gold.sales_forecast_12m"))

print("Latest source date:", last_date)
print("Training through complete month:", last_complete)
print("Forecast range:", forecast_values[0][0], "to", forecast_values[-1][0])
print("Raw YoY growth:", raw_growth, "bounded factor:", growth)
print("Seasonal-naive 12-month backtest WAPE:", wape)
print("Forecast total INR:", sum(value for _, value in forecast_values))
display(result.orderBy("MonthStart"))
