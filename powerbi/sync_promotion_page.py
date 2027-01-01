"""Copy the saved Promotion Impact page from a live-connected Fabric PBIX export.

This copies report-definition JSON only; the semantic model remains in Fabric.
Usage: python sync_promotion_page.py --export PATH_TO_EXPORTED_PBIX
"""

import argparse
import json
import zipfile
from pathlib import Path


PAGE_ID = "2ddc71cea7053115450e"
PAGES = Path(__file__).resolve().parent / "NorthStar_Fabric_Report_Final.Report" / "definition" / "pages"
PREFIX = f"Report/definition/pages/{PAGE_ID}/"


def main(export: Path) -> None:
    order_path = PAGES / "pages.json"
    local_order = json.loads(order_path.read_text(encoding="utf-8"))
    if PAGE_ID in local_order["pageOrder"] or (PAGES / PAGE_ID).exists():
        raise ValueError("Promotion Impact page is already in the PBIP")

    with zipfile.ZipFile(export) as archive:
        service_order = json.loads(archive.read("Report/definition/pages/pages.json"))
        if service_order["pageOrder"][:-1] != local_order["pageOrder"]:
            raise ValueError("Service and PBIP page orders differ before Promotion Impact")
        if service_order["pageOrder"][-1] != PAGE_ID:
            raise ValueError("Promotion Impact is not the last exported page")

        members = [name for name in archive.namelist() if name.startswith(PREFIX)]
        if len(members) != 4:  # page.json, text box, two charts
            raise ValueError(f"Expected four Promotion Impact definition files, found {len(members)}")
        for member in members:
            relative = Path(member.removeprefix(PREFIX))
            if not relative.parts or ".." in relative.parts or relative.name not in {"page.json", "visual.json"}:
                raise ValueError(f"Unexpected export member: {member}")
            payload = archive.read(member)
            json.loads(payload)
            destination = PAGES / PAGE_ID / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(payload)

    local_order["pageOrder"].append(PAGE_ID)
    local_order["activePageName"] = PAGE_ID
    order_path.write_text(json.dumps(local_order, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Added Promotion Impact and its three visuals to PBIP")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path, required=True)
    main(parser.parse_args().export)
