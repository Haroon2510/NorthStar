"""Add the validated Sales Performance page to the checked-in PBIP report.

The live Fabric report was authored separately in the browser. This script keeps
the portable PBIP definition aligned with its seven sales visuals.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent / "NorthStar_Fabric_Report_Final.Report" / "definition" / "pages"
PAGE_ID = "ff9ff6494302284d00b1"


def read(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def rename(value: object, replacements: dict[str, str]) -> object:
    if isinstance(value, dict):
        return {key: rename(item, replacements) for key, item in value.items()}
    if isinstance(value, list):
        return [rename(item, replacements) for item in value]
    if isinstance(value, str):
        for old, new in replacements.items():
            value = value.replace(old, new)
    return value


def visual_id(label: str) -> str:
    return hashlib.sha1(f"northstar-sales-{label}".encode()).hexdigest()[:20]


def add_visual(label: str, template: dict, replacements: dict[str, str], x: int,
               y: int, width: int, height: int, order: int) -> None:
    visual = rename(copy.deepcopy(template), replacements)
    name = visual_id(label)
    visual["name"] = name
    visual["position"] = {
        "x": x, "y": y, "z": order, "height": height,
        "width": width, "tabOrder": order,
    }
    for index, item in enumerate(visual.get("filterConfig", {}).get("filters", [])):
        item["name"] = visual_id(f"{label}-filter-{index}")
    write(ROOT / PAGE_ID / "visuals" / name / "visual.json", visual)


def main() -> None:
    card = read("028bd450308c0cd207ea/visuals/0de2e9f53cc02b9cdbb6/visual.json")
    line = read("152170983ac828489e78/visuals/fb47f741c4b3d1be3816/visual.json")
    bar = read("028bd450308c0cd207ea/visuals/4dbb2fe5c840aab355b5/visual.json")

    measures = ["Net Sales", "Gross Margin %", "Net Units Sold", "Sales Lines", "Gross Margin INR"]
    for order, measure in enumerate(measures, start=1):
        add_visual(measure, card, {
            "fact_purchase_orders": "fact_sales",
            "PO Fill Rate %": measure,
        }, 10 + 300 * (order - 1), 10, 280, 280, order)

    add_visual("Net Sales by CalendarDate", line, {
        "fact_purchase_orders": "fact_sales",
        "Ordered Value": "Net Sales",
    }, 10, 320, 900, 500, 6)
    add_visual("Net Sales by Channel", bar, {
        "dim_supplier": "fact_sales",
        "SupplierName": "Channel",
        "fact_purchase_orders": "fact_sales",
        "Ordered Value": "Net Sales",
    }, 930, 320, 900, 500, 7)

    page = read("e8101225be12ec1ce529/page.json")
    page.update(name=PAGE_ID, displayName="Sales Performance")
    write(ROOT / PAGE_ID / "page.json", page)

    pages = read("pages.json")
    if PAGE_ID not in pages["pageOrder"]:
        pages["pageOrder"].append(PAGE_ID)
    pages["activePageName"] = PAGE_ID
    write(ROOT / "pages.json", pages)


if __name__ == "__main__":
    main()
