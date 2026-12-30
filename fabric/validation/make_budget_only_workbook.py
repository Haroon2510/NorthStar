"""Make a minimal budget-only XLSX from the supplied NorthStar source workbook.

This keeps the original file untouched and avoids date-cell and unrelated-sheet
features rejected by the Fabric gateway reader. Dates are ISO text so the
Silver transform must parse Month explicitly.
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape


NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def make_sheet(source: Path) -> tuple[bytes, int]:
    with zipfile.ZipFile(source) as archive:
        root = ET.fromstring(archive.read("xl/worksheets/sheet2.xml"))
    rows = []
    for row in root.findall(f".//{{{NS}}}sheetData/{{{NS}}}row"):
        cells = []
        for cell in row.findall(f"{{{NS}}}c"):
            ref = cell.attrib["r"]
            kind = cell.attrib.get("t", "n")
            value = cell.findtext(f"{{{NS}}}v")
            if value is None:
                continue
            if kind == "d":
                value = value[:10]
            if kind in {"str", "s", "d"}:
                if kind == "s":
                    raise ValueError("Shared strings are not expected in the source budget sheet")
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
            elif kind == "n":
                cells.append(f'<c r="{ref}"><v>{escape(value)}</v></c>')
            else:
                raise ValueError(f"Unexpected cell type {kind} at {ref}")
        rows.append(f'<row r="{row.attrib["r"]}">{"".join(cells)}</row>')
    if len(rows) != 1921:
        raise ValueError(f"Expected header plus 1,920 data rows; found {len(rows)}")
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<worksheet xmlns="{NS}"><sheetData>{"".join(rows)}</sheetData></worksheet>'
    )
    return xml.encode("utf-8"), len(rows) - 1


def make_workbook(source: Path, target: Path) -> int:
    if source.resolve() == target.resolve():
        raise ValueError("Source and target must differ")
    if target.exists():
        raise FileExistsError(target)
    sheet, count = make_sheet(source)
    parts = {
        "[Content_Types].xml": b'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>''',
        "_rels/.rels": b'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>''',
        "xl/workbook.xml": b'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<sheets><sheet name="Monthly Budget" sheetId="1" r:id="rId1"/></sheets>
</workbook>''',
        "xl/_rels/workbook.xml.rels": b'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
</Relationships>''',
        "xl/worksheets/sheet1.xml": sheet,
    }
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts.items():
            ET.fromstring(content)
            archive.writestr(name, content)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise ValueError("Workbook ZIP failed validation")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    print(f"Wrote {make_workbook(args.source, args.target)} budget rows: {args.target}")
