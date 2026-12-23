import io, json
from dataclasses import asdict
from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from app import main
from app.integrations.vmware import VCenterConfig, VCenterTimeoutError
from app.integrations.vmware import connector as module
from app.providers import vmware as live
from app.providers.models import VM, VCenter

def fake_collect(connector, label):
    if label == "down.test":
        raise VCenterTimeoutError("vCenter did not respond within the timeout.")
    return {"vcenters": [VCenter(label, "Connected", 1, 0, 0, 1, label)],
            "vms": [VM(name="=same-name", vcenter=label, id="vm-1")]}, []

@pytest.fixture
def configs(monkeypatch):
    monkeypatch.setattr(module, "SmartConnect", MagicMock())
    monkeypatch.setattr(module, "Disconnect", MagicMock())
    monkeypatch.setattr(live, "collect_inventory", fake_collect)
    items = [VCenterConfig(h, "u", "p") for h in ("a.test", "b.test", "down.test")]
    monkeypatch.setattr(VCenterConfig, "all_from_env", lambda: (items, []))
    yield items
    main.app.state.live = None

def test_multiple_vcenters_stay_separate_and_serializable(configs):
    snap = live.VMwareProvider().load()
    assert [v["vCenter"] for v in snap.data["vms"]] == ["a.test", "b.test"]
    assert snap.data["vcenters"][2]["Status"] == "Unavailable" and len(snap.warnings) == 1
    json.dumps(asdict(snap))

def test_dashboard_live_flow(configs):
    with TestClient(main.app) as client:
        assert client.post("/live/collect", data={"token": "wrong"}).status_code == 403
        module.SmartConnect.assert_not_called()
        assert "LIVE VMWARE DATA" in client.post("/live/collect", data={"token": main.TOKEN}).text
        for url in ["/"] + [f"/inventory/{k}" for k in main.PAGES]:
            assert client.get(url).status_code == 200
        book = load_workbook(io.BytesIO(client.get("/export/excel").content))
        assert book["vInfo"]["A2"].value == "'=same-name" and book["vHost"].max_row == 1
        assert client.get("/export/csv.zip").status_code == 200
        assert "DEMO DATA" in client.post("/live/demo", data={"token": main.TOKEN}).text

def test_numbered_env_configs(monkeypatch):
    for key in ("HOST", "USERNAME", "PASSWORD"):
        monkeypatch.delenv("VCENTER_" + key, raising=False)
        monkeypatch.setenv("VCENTER_1_" + key, "x.test")
    monkeypatch.setenv("VCENTER_2_HOST", "y.test")
    found, errors = VCenterConfig.all_from_env()
    assert [c.host for c in found] == ["x.test"] and len(errors) == 1
