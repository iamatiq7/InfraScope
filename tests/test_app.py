import csv, io, zipfile
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from app.main import PAGES, app
from app.services.inventory import get_inventory, summary

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_dashboard_and_pages():
    for url in ["/"] + [f"/inventory/{k}" for k in PAGES]:
        r = client.get(url)
        assert r.status_code == 200 and "DEMO DATA" in r.text
    assert client.get("/inventory/nope").status_code == 404

def test_demo_inventory():
    d, s = get_inventory(), summary()
    assert [len(d[k]) for k in ("vcenters", "clusters", "hosts", "vms", "datastores")] == [2, 4, 8, 30, 6]
    assert len({h["Datacenter"] for h in d["hosts"]}) == 3
    assert s["Powered-on VMs"] + s["Powered-off VMs"] == 30
    assert s["Datastore used GB"] + s["Datastore free GB"] == s["Datastore capacity GB"]

def test_excel():
    wb = load_workbook(io.BytesIO(client.get("/export/excel").content))
    assert wb.sheetnames == ["Summary", "vCenter", "vInfo", "vHost", "vCluster", "vDatastore", "vNetwork"]
    assert all(ws.freeze_panes == "A2" and ws.auto_filter.ref for ws in wb)
    assert wb["vInfo"].max_row == 31

def test_csv_and_zip():
    text = client.get("/export/csv/vInfo").content.decode("utf-8-sig")
    assert len(list(csv.DictReader(io.StringIO(text)))) == 30
    z = zipfile.ZipFile(io.BytesIO(client.get("/export/csv.zip").content))
    assert len(z.namelist()) == 7 and z.testzip() is None
    assert client.get("/export/csv/nope").status_code == 404

def test_dashboard_components():
    html = client.get("/").text
    for text in ["Total vCenters", "Total ESXi hosts", "Total virtual machines", "Powered-on VMs", "Powered-off VMs",
                 "Total clusters", "Total datastores", "Total storage capacity", "VM power state",
                 "VMs by vCenter", "Host utilization", "Datastore utilization", "col=Power&amp;val=On", "Critical"]:
        assert text in html

def test_demo_utilization():
    hosts = get_inventory()["hosts"]
    assert all(0 <= h[k] <= 100 for h in hosts for k in ("CPU Used %", "Memory Used %"))
    assert summary()["Datastores"] == 6
