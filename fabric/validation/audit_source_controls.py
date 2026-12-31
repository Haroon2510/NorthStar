"""Read the original synthetic source files and print aggregate load controls.

No source rows or identifiers are written to the output. The result is a
baseline for comparing a later Bronze copy, incremental merge, or rerun.
"""

import argparse
import csv
import json
from decimal import Decimal
from pathlib import Path


SOURCES = {
    "customers": ("02_azure_blob/dimensions/customers.csv", "CustomerID", None,
                  ()),
    "sales": ("02_azure_blob/sales_all_2023_2025.csv", "SalesLineID",
              "SourceModifiedUTC", ("NetSalesINR", "GrossSalesINR", "TaxAmountINR")),
    "inventory": ("04_azure_sql/inventory_live.csv", "InventoryKey",
                  "ModifiedUTC", ("OnHandQty", "ReservedQty")),
    "purchase_orders": ("04_azure_sql/supplier_purchase_orders.csv",
                        "PurchaseOrderID", "ModifiedUTC", ("OrderQty", "ReceivedQty")),
    "shipments": ("03_sql_server/shipment_operations.csv", "ShipmentID",
                  "ModifiedUTC", ("FreightCostINR",)),
}


def audit_csv(path: Path, key: str, watermark: str | None, totals: tuple[str, ...]):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {key, *totals}
        if watermark:
            required.add(watermark)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name} lacks columns: {sorted(missing)}")

        count = blank_keys = blank_watermarks = 0
        keys: set[str] = set()
        max_watermark = None
        sums = {field: Decimal(0) for field in totals}
        for row in reader:
            count += 1
            value = (row[key] or "").strip()
            if value:
                keys.add(value)
            else:
                blank_keys += 1
            if watermark:
                modified = (row[watermark] or "").strip()
                if modified:
                    # Source timestamps are consistently ISO-8601 UTC, so lexical
                    # order is chronological. Do not infer a watermark for blanks.
                    max_watermark = max(max_watermark or modified, modified)
                else:
                    blank_watermarks += 1
            for field in totals:
                raw = (row[field] or "").strip()
                if not raw:
                    raise ValueError(f"{path.name} has a blank {field} at row {count}")
                sums[field] += Decimal(raw)

    result = {
        "rows": count,
        "distinct_nonblank_keys": len(keys),
        "blank_keys": blank_keys,
        "duplicate_key_rows": count - blank_keys - len(keys),
        "totals": {field: str(value) for field, value in sums.items()},
    }
    if watermark:
        result["max_source_modified_utc"] = max_watermark
        result["blank_source_modified_utc"] = blank_watermarks
    return result


def audit(root: Path):
    controls = {}
    for name, (relative, key, watermark, totals) in SOURCES.items():
        controls[name] = audit_csv(root / relative, key, watermark, totals)
    return controls


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.source_root), indent=2))
