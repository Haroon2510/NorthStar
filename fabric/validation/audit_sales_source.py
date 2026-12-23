"""Audit the synthetic monthly sales CSVs before Azure Blob ingestion.

Usage: python audit_sales_source.py "C:\\...\\02_azure_blob\\sales"
The script prints aggregate counts only; it does not copy or modify source rows.
"""

import argparse
import csv
import json
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


REQUIRED = {
    "SalesLineID", "OrderID", "OrderDate", "ProductID", "StoreID", "Channel",
    "CustomerID", "Quantity", "GrossSalesINR", "NetSalesINR", "SourceModifiedUTC",
}


def audit(root: Path) -> dict:
    paths = sorted(root.glob("year=*/month=*/*.csv"))
    if not paths:
        raise ValueError(f"No partitioned sales CSVs found under {root}")

    counts = Counter()
    ids = Counter()
    dates = []
    net_total = Decimal("0")
    partitions = set()
    for path in paths:
        year = path.parent.parent.name
        month = path.parent.name
        partitions.add(f"{year}/{month}")
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not REQUIRED.issubset(reader.fieldnames or []):
                raise ValueError(f"Missing required columns in {path}")
            for row in reader:
                counts["rows"] += 1
                sales_id = row["SalesLineID"].strip()
                if sales_id:
                    ids[sales_id] += 1
                else:
                    counts["missing_sales_line_id"] += 1
                for column in ("CustomerID", "ProductID", "StoreID"):
                    if not row[column].strip():
                        counts[f"missing_{column.lower()}"] += 1
                if row["Channel"] != row["Channel"].strip():
                    counts["channel_whitespace"] += 1
                try:
                    order_date = date.fromisoformat(row["OrderDate"].strip())
                    dates.append(order_date)
                    if (year, month) != (f"year={order_date.year}", f"month={order_date.month:02d}"):
                        counts["partition_date_mismatch"] += 1
                except ValueError:
                    counts["invalid_order_date"] += 1
                try:
                    quantity = int(row["Quantity"])
                    if quantity < 0:
                        counts["negative_quantity"] += 1
                    if quantity == 0:
                        counts["zero_quantity"] += 1
                except ValueError:
                    counts["invalid_quantity"] += 1
                try:
                    net_total += Decimal(row["NetSalesINR"])
                except InvalidOperation:
                    counts["invalid_net_sales"] += 1

    return {
        "file_count": len(paths),
        "partition_count": len(partitions),
        "row_count": counts["rows"],
        "distinct_nonblank_sales_line_ids": len(ids),
        "duplicate_sales_line_rows": sum(n - 1 for n in ids.values()),
        "min_order_date": min(dates).isoformat() if dates else None,
        "max_order_date": max(dates).isoformat() if dates else None,
        "net_sales_inr_raw": str(net_total),
        "quality_counts": {key: counts[key] for key in (
            "missing_sales_line_id", "missing_customerid", "missing_productid",
            "missing_storeid", "channel_whitespace", "partition_date_mismatch",
            "invalid_order_date", "negative_quantity", "zero_quantity",
            "invalid_quantity", "invalid_net_sales",
        )},
    }


def combine(root: Path, output: Path) -> int:
    """Create one upload-ready CSV from the partitioned source without changing it."""
    paths = sorted(root.glob("year=*/month=*/*.csv"))
    if not paths:
        raise ValueError(f"No partitioned sales CSVs found under {root}")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    if root in output.parents:
        raise ValueError("Place the combined file outside the partitioned sales tree")

    count = 0
    expected = None
    with output.open("x", encoding="utf-8", newline="") as target:
        writer = None
        for path in paths:
            with path.open("r", encoding="utf-8-sig", newline="") as source:
                reader = csv.DictReader(source)
                if expected is None:
                    expected = reader.fieldnames
                    writer = csv.DictWriter(target, fieldnames=expected)
                    writer.writeheader()
                elif reader.fieldnames != expected:
                    raise ValueError(f"Column mismatch in {path}")
                for row in reader:
                    writer.writerow(row)
                    count += 1
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sales_root", type=Path)
    parser.add_argument("--combined-output", type=Path,
                        help="Optional one-file upload copy outside the sales partition tree")
    args = parser.parse_args()
    summary = audit(args.sales_root)
    if args.combined_output:
        summary["combined_rows"] = combine(args.sales_root, args.combined_output)
        summary["combined_output"] = str(args.combined_output)
    print(json.dumps(summary, indent=2))
