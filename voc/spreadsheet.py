"""Minimal spreadsheet helpers (stdlib only, no openpyxl/pandas dependency)."""
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, time, timedelta


def read_xlsx_rows(data: bytes) -> list[dict[str, str]]:
    """First worksheet of an .xlsx as list of dicts keyed by the header row (stdlib only)."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
                strings.append("".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")))
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))

    rows = []
    for row in sheet.iter(f"{{{ns['m']}}}row"):
        cells = {}
        for c in row.findall("m:c", ns):
            col = re.match(r"[A-Z]+", c.get("r")).group(0)
            t = c.get("t")
            if t == "inlineStr":
                value = "".join(x.text or "" for x in c.iter(f"{{{ns['m']}}}t"))
            else:
                v = c.find("m:v", ns)
                value = v.text if v is not None else ""
                if t == "s":
                    value = strings[int(value)]
            cells[col] = (value or "").strip()
        rows.append(cells)

    if not rows:
        return []
    header = rows[0]
    return [
        {header[col]: value for col, value in r.items() if col in header}
        for r in rows[1:]
        if any(r.values())
    ]


def parse_date(value: str) -> date:
    """Date cell: 'DD.MM.YYYY' text or an Excel serial number."""
    if re.fullmatch(r"\d+(\.\d+)?", value):
        return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()
    return datetime.strptime(value, "%d.%m.%Y").date()


def parse_time(value: str) -> time:
    """Time cell: fraction of a day (0.5 = 12:00), whole hours ('16') or 'HH:MM'."""
    if ":" in value:
        return datetime.strptime(value[:5], "%H:%M").time()
    f = float(value)
    minutes = round((f if f < 1 else f / 24) * 24 * 60)
    return time(minutes // 60 % 24, minutes % 60)
