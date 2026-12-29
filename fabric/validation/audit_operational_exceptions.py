"""Summarize synthetic operational source exceptions without exporting records.

Usage: python audit_operational_exceptions.py --source-root <original injection pack>
"""

import argparse
import csv
import json
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def parse_date(value):
    return date.fromisoformat(value) if value else None


def audit(root):
    inventory = root / "04_azure_sql" / "inventory_live.csv"
    shipments = root / "03_sql_server" / "shipment_operations.csv"
    counts = Counter()
    affected_inventory = set()
    affected_shipments = set()
    inventory_value_exposure = Decimal(0)
    shipment_freight_exposure = Decimal(0)
    inventory_rows = shipment_rows = 0

    for row in rows(inventory):
        inventory_rows += 1
        on_hand = int(row["OnHandQty"])
        reserved = int(row["ReservedQty"])
        rules = []
        if on_hand < 0:
            rules.append("NEGATIVE_ON_HAND")
        if reserved > on_hand:
            rules.append("RESERVED_EXCEEDS_ON_HAND")
        if rules:
            counts.update(rules)
            affected_inventory.add(row["InventoryKey"])
            # Potential magnitude of distorted available-stock value, not loss.
            inventory_value_exposure += abs(
                Decimal(on_hand - reserved) * Decimal(row["UnitCostINR"])
            )

    for row in rows(shipments):
        shipment_rows += 1
        ship = parse_date(row["ShipDate"])
        promised = parse_date(row["PromisedDate"])
        delivered = parse_date(row["DeliveredDate"])
        rules = []
        if ship and promised and promised < ship:
            rules.append("PROMISE_BEFORE_SHIP")
        if row["ShipmentStatus"].lower() == "delivered" and delivered is None:
            rules.append("DELIVERED_DATE_MISSING")
        if rules:
            counts.update(rules)
            affected_shipments.add(row["ShipmentID"])
            shipment_freight_exposure += Decimal(row["FreightCostINR"])

    result = {
        "source_rows": {"inventory": inventory_rows, "shipments": shipment_rows},
        "violations_by_rule": dict(sorted(counts.items())),
        "total_rule_violations": sum(counts.values()),
        "distinct_affected_records": {
            "inventory": len(affected_inventory),
            "shipments": len(affected_shipments),
        },
        "inventory_abs_available_value_exposure_inr": str(inventory_value_exposure),
        "shipment_freight_exposure_inr": str(shipment_freight_exposure),
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.source_root), indent=2))
