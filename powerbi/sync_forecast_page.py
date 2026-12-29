"""Copy the saved forecast page from the Fabric service export into the PBIP.

The export is live-connected. Only the report page definition is copied; the
semantic model remains in Fabric.
"""

import json
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXPORT = ROOT / "NorthStar_Fabric_Report_Service_2026-12-29_Forecast.pbix"
PAGES = ROOT / "NorthStar_Fabric_Report_Final.Report" / "definition" / "pages"
PAGE_ID = "d58300086e9054114414"
SOURCE_PREFIX = f"Report/definition/pages/{PAGE_ID}/"


def main() -> None:
    with zipfile.ZipFile(EXPORT) as archive:
        service_pages = json.loads(archive.read("Report/definition/pages/pages.json"))
        local_pages_path = PAGES / "pages.json"
        local_pages = json.loads(local_pages_path.read_text(encoding="utf-8"))
        assert service_pages["pageOrder"][:-1] == local_pages["pageOrder"]
        assert service_pages["pageOrder"][-1] == PAGE_ID

        members = [name for name in archive.namelist() if name.startswith(SOURCE_PREFIX)]
        assert len(members) == 3, members  # page.json and two visual.json files
        assert not (PAGES / PAGE_ID).exists(), "Page is already in PBIP"

        for member in members:
            relative = Path(member.removeprefix(SOURCE_PREFIX))
            assert relative.parts and ".." not in relative.parts
            assert relative.name in {"page.json", "visual.json"}
            destination = PAGES / PAGE_ID / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            payload = archive.read(member)
            json.loads(payload)
            destination.write_bytes(payload)

        local_pages["pageOrder"].append(PAGE_ID)
        local_pages["activePageName"] = PAGE_ID
        local_pages_path.write_text(
            json.dumps(local_pages, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"Added {PAGE_ID} with two visuals to PBIP")


if __name__ == "__main__":
    main()
