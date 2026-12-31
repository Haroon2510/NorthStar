"""Copy the saved 2026 Budget Plan page from a live-connected Fabric export.

Only the report definition is copied. The semantic model remains in Fabric.
Run once after placing the service PBIX export beside this script.
"""

import json
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXPORT = ROOT / "NorthStar_Fabric_Report_Service_2026-12-30_Budget.pbix"
PAGES = ROOT / "NorthStar_Fabric_Report_Final.Report" / "definition" / "pages"
PAGE_ID = "fc6f9366a79785d171ea"
SOURCE_PREFIX = f"Report/definition/pages/{PAGE_ID}/"


def main() -> None:
    local_order_path = PAGES / "pages.json"
    local_order = json.loads(local_order_path.read_text(encoding="utf-8"))
    assert not (PAGES / PAGE_ID).exists(), "Budget page is already in PBIP"

    with zipfile.ZipFile(EXPORT) as archive:
        service_order = json.loads(archive.read("Report/definition/pages/pages.json"))
        assert service_order["pageOrder"][:-1] == local_order["pageOrder"]
        assert service_order["pageOrder"][-1] == PAGE_ID

        members = [
            name for name in archive.namelist() if name.startswith(SOURCE_PREFIX)
        ]
        assert len(members) == 10, members  # page.json and nine visual.json files
        for member in members:
            relative = Path(member.removeprefix(SOURCE_PREFIX))
            assert relative.parts and ".." not in relative.parts
            assert relative.name in {"page.json", "visual.json"}
            payload = archive.read(member)
            json.loads(payload)
            destination = PAGES / PAGE_ID / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(payload)

    local_order["pageOrder"].append(PAGE_ID)
    local_order["activePageName"] = PAGE_ID
    local_order_path.write_text(
        json.dumps(local_order, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Added {PAGE_ID} with nine saved visuals to PBIP")


if __name__ == "__main__":
    main()
