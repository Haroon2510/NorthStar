"""Convert ISO-date XLSX cells to Excel serial dates for Fabric's Excel reader.

The original workbook is never modified. This addresses the observed NPOI
"Requested value 'd' was not found" error for OOXML cells with t="d".
"""

from __future__ import annotations

import argparse
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path


CELL = re.compile(
    rb'<x:c(?P<attrs>[^>]*\bt="d"[^>]*)><x:v>(?P<value>[^<]+)</x:v></x:c>'
)
SHEET = re.compile(r"xl/worksheets/sheet\d+\.xml")
EXCEL_EPOCH = datetime(1899, 12, 30, tzinfo=timezone.utc)


def convert_sheet(xml: bytes) -> tuple[bytes, int]:
    expected = xml.count(b't="d"')

    def replacement(match: re.Match[bytes]) -> bytes:
        stamp = datetime.fromisoformat(
            match.group("value").decode("ascii").replace("Z", "+00:00")
        )
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        serial = (stamp.astimezone(timezone.utc) - EXCEL_EPOCH).total_seconds() / 86400
        attrs = match.group("attrs").replace(b't="d"', b't="n"', 1)
        value = f"{serial:.10f}".rstrip("0").rstrip(".").encode("ascii")
        return b"<x:c" + attrs + b"><x:v>" + value + b"</x:v></x:c>"

    updated, count = CELL.subn(replacement, xml)
    if count != expected:
        raise ValueError(f"Matched {count} date cells but found {expected}")
    return updated, count


def convert(source: Path, target: Path) -> int:
    if source.resolve() == target.resolve():
        raise ValueError("Source and target must differ; preserve the original workbook")
    if target.exists():
        raise FileExistsError(target)
    count = 0
    with zipfile.ZipFile(source) as reader, zipfile.ZipFile(target, "w") as writer:
        for info in reader.infolist():
            payload = reader.read(info.filename)
            if SHEET.fullmatch(info.filename):
                payload, changed = convert_sheet(payload)
                count += changed
            writer.writestr(info, payload)
    with zipfile.ZipFile(target) as check:
        if check.testzip() is not None:
            raise ValueError("Converted workbook failed ZIP validation")
        for name in check.namelist():
            if SHEET.fullmatch(name) and b't="d"' in check.read(name):
                raise ValueError(f"Unsupported date cells remain in {name}")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    print(f"Converted {convert(args.source, args.target)} date cells: {args.target}")
