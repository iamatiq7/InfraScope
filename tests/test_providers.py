import os
from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
from app.integrations.vmware import connector as module
from app.main import PAGES, app
from app.providers.models import VCenter
from app.providers import get_provider, vmware as live

@pytest.fixture
def no_vcenter(monkeypatch):
    for key in [k for k in os.environ if k.startswith("VCENTER_")]:
        monkeypatch.delenv(key)
    connect = MagicMock()
    monkeypatch.setattr(module, "SmartConnect", connect)
    return connect

def test_app_works_and_never_connects(no_vcenter):
    with TestClient(app) as client:
        urls = ["/", "/health", "/export/excel", "/export/csv.zip"] + [f"/inventory/{k}" for k in PAGES]
        assert all(client.get(u).status_code == 200 for u in urls)
    get_provider("vmware")  # construction alone must not connect
    no_vcenter.assert_not_called()

def test_demo_provider_is_default(no_vcenter):
    snapshot = get_provider().load()
    assert snapshot.is_demo and len(snapshot.data["vms"]) == 30

def test_vmware_provider_needs_configuration(no_vcenter):
    with pytest.raises(ValueError):
        get_provider("vmware").load()
    no_vcenter.assert_not_called()

def test_vmware_provider_load(monkeypatch, no_vcenter):
    monkeypatch.setattr(module, "Disconnect", MagicMock())
    monkeypatch.setattr(live, "collect_inventory", lambda c, label: ({"vcenters": [VCenter(label, "Connected", 0, 0, 0, 0, "u")]}, []))
    config = live.VCenterConfig("vc.example.test", "user", "placeholder")
    snapshot = live.VMwareProvider(config).load()
    assert not snapshot.is_demo and snapshot.source == "vmware"
    no_vcenter.assert_called_once()
    module.Disconnect.assert_called_once()

def test_unknown_provider():
    with pytest.raises(ValueError):
        get_provider("other")
