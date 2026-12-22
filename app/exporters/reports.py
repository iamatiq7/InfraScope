import csv, io, zipfile
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from app.services.inventory import get_inventory, summary

SHEETS = {"Summary": None, "vCenter": "vcenters", "vInfo": "vms", "vHost": "hosts",
          "vCluster": "clusters", "vDatastore": "datastores", "vNetwork": "networks"}

def rows(name: str) -> list[dict]:
    data = ([{"Metric": k, "Value": v} for k, v in summary().items()] if name == "Summary"
            else get_inventory()[SHEETS[name]])
    return [{**r, "Data Source": "DEMO DATA"} for r in data]

def to_csv(name: str) -> bytes:
    data, out = rows(name), io.StringIO()
    w = csv.DictWriter(out, data[0].keys())
    w.writeheader()
    w.writerows(data)
    return out.getvalue().encode("utf-8-sig")  # BOM for Excel on Windows

def to_zip() -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in SHEETS:
            z.writestr(f"DEMO_{name}.csv", to_csv(name))
    return out.getvalue()

def to_xlsx() -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    for name in SHEETS:
        ws, data = wb.create_sheet(name), rows(name)
        ws.append(list(data[0]))
        for r in data:
            ws.append(list(r.values()))
        for i, col in enumerate(ws.columns, 1):
            col[0].font = Font(bold=True, color="FFFFFF")
            col[0].fill = PatternFill("solid", fgColor="14324A")
            col[0].alignment = Alignment(vertical="center")
            ws.column_dimensions[get_column_letter(i)].width = min(max(len(str(c.value)) for c in col) + 4, 45)
            for c in col[1:]:
                if isinstance(c.value, int):
                    c.number_format = "#,##0"
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
