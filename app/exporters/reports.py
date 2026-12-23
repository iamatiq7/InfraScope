import csv, io, zipfile
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from app.providers import InventorySnapshot, get_provider
from app.providers.models import MODELS, columns
from app.services.inventory import summary

SHEETS = {"Summary": None, "vCenter": "vcenters", "vInfo": "vms", "vHost": "hosts",
          "vCluster": "clusters", "vDatastore": "datastores", "vNetwork": "networks"}

def rows(name: str, snap: InventorySnapshot) -> tuple[list[str], list[dict]]:
    if name == "Summary":
        header = ["Metric", "Value"]
        data = [{"Metric": k, "Value": v} for k, v in summary(snap.data).items()]
        if not snap.is_demo:
            data += [{"Metric": "Collected at", "Value": snap.collected_at}]
            data += [{"Metric": "Warning", "Value": w} for w in snap.warnings]
    else:
        data = snap.data[SHEETS[name]]
        header = list(data[0]) if data else columns(MODELS[SHEETS[name]])
    source = "DEMO DATA" if snap.is_demo else "LIVE VMWARE"
    return header + ["Data Source"], [{**{k: safe(v) for k, v in r.items()}, "Data Source": source} for r in data]

def safe(value):
    """Stop spreadsheet programs treating inventory text as a formula."""
    return "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")) else value

def to_csv(name: str, snap: InventorySnapshot | None = None) -> bytes:
    header, data = rows(name, snap or get_provider().load())
    out = io.StringIO()
    w = csv.DictWriter(out, header)
    w.writeheader()
    w.writerows(data)
    return out.getvalue().encode("utf-8-sig")  # BOM for Excel on Windows

def to_zip(snap: InventorySnapshot | None = None) -> bytes:
    snap = snap or get_provider().load()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in SHEETS:
            z.writestr(f"{'DEMO' if snap.is_demo else 'LIVE'}_{name}.csv", to_csv(name, snap))
    return out.getvalue()

def to_xlsx(snap: InventorySnapshot | None = None) -> bytes:
    snap = snap or get_provider().load()
    wb = Workbook()
    wb.remove(wb.active)
    for name in SHEETS:
        ws, (header, data) = wb.create_sheet(name), rows(name, snap)
        ws.append(header)
        for r in data:
            ws.append([r.get(k) for k in header])
        for i, col in enumerate(ws.columns, 1):
            col[0].font = Font(bold=True, color="FFFFFF")
            col[0].fill = PatternFill("solid", fgColor="14324A")
            col[0].alignment = Alignment(vertical="center")
            ws.column_dimensions[get_column_letter(i)].width = min(max(len(str(c.value)) for c in col) + 4, 45)
            for c in col[1:]:
                if isinstance(c.value, (int, float)):
                    c.number_format = "#,##0" if isinstance(c.value, int) else "#,##0.0"
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
