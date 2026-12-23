import ssl
from unittest.mock import MagicMock
import pytest
from pyVmomi import vim
from app.integrations import vmware
from app.integrations.vmware import connector as module

CONFIG = vmware.VCenterConfig("vc.example.test", "user", "s3cret-value")

@pytest.fixture
def sdk(monkeypatch):
    connect, disconnect = MagicMock(), MagicMock()
    monkeypatch.setattr(module, "SmartConnect", connect)
    monkeypatch.setattr(module, "Disconnect", disconnect)
    return connect, disconnect

def test_success_verifies_tls_and_disconnects(sdk):
    connect, disconnect = sdk
    connect.return_value.RetrieveContent.return_value.about.version = "8.0"
    assert vmware.VCenterConnector(CONFIG).test_connection()["version"] == "8.0"
    kwargs = connect.call_args.kwargs
    assert kwargs["sslContext"].verify_mode == ssl.CERT_REQUIRED and kwargs["sslContext"].check_hostname
    assert kwargs["httpConnectionTimeout"] == 30
    disconnect.assert_called_once_with(connect.return_value)

@pytest.mark.parametrize("raised, expected", [
    (vim.fault.InvalidLogin(), vmware.VCenterAuthError),
    (TimeoutError("s3cret-value"), vmware.VCenterTimeoutError),
    (ssl.SSLCertVerificationError(), vmware.VCenterError),
])
def test_connect_errors_are_safe(sdk, caplog, raised, expected):
    sdk[0].side_effect = raised
    with pytest.raises(expected) as error:
        vmware.VCenterConnector(CONFIG).connect()
    assert "s3cret" not in str(error.value) + caplog.text + repr(CONFIG)
    sdk[1].assert_not_called()

def test_disconnect_is_idempotent_and_tolerates_failure(sdk):
    sdk[1].side_effect = OSError
    connector = vmware.VCenterConnector(CONFIG).connect()
    connector.disconnect()
    connector.disconnect()
    assert sdk[1].call_count == 1

def test_env_config(monkeypatch):
    for key, value in {"VCENTER_HOST": "h", "VCENTER_USERNAME": "u", "VCENTER_PASSWORD": "p",
                       "VCENTER_PORT": "8443", "VCENTER_VERIFY_TLS": "oops"}.items():
        monkeypatch.setenv(key, value)
    config = vmware.VCenterConfig.from_env()
    assert config.port == 8443 and config.verify_tls
    monkeypatch.delenv("VCENTER_PASSWORD")
    with pytest.raises(ValueError):
        vmware.VCenterConfig.from_env()

def page(obj, token=None, **props):
    items = []
    for key, value in props.items():
        item = MagicMock(val=value)
        item.name = key.replace("__", ".")
        items.append(item)
    return MagicMock(objects=[MagicMock(obj=obj, propSet=items)], token=token)

def test_collect_inventory_with_paging(sdk):
    content = sdk[0].return_value.RetrieveContent.return_value
    content.about.instanceUuid = "uuid-1"
    view = MagicMock(spec=vim.view.ContainerView)
    content.viewManager.CreateContainerView.return_value = view
    dc, folder = vim.Datacenter("dc1"), vim.Folder("f1")
    cluster, host = vim.ClusterComputeResource("c1"), vim.HostSystem("h1")
    pages = {
        vim.Datacenter: page(dc, name="DC1"),
        vim.Folder: page(folder, parent=dc),
        vim.ComputeResource: page(cluster, name="cl1", parent=folder),
        vim.HostSystem: page(host, name="esx1", parent=cluster, summary__hardware__numCpuCores=10,
                             summary__hardware__cpuMhz=2000, summary__quickStats__overallCpuUsage=5000),
        vim.VirtualMachine: page(vim.VirtualMachine("v1"), token="next", name="vm1", runtime__host=host,
                                 runtime__powerState="poweredOn", summary__storage__committed=2 * 1024**3),
        vim.Network: page(vim.Network("n1"), name="net1"),
    }
    pc = content.propertyCollector

    def retrieve(specs, options):
        kind = specs[0].propSet[0].type
        if kind is vim.Datastore:
            raise TimeoutError
        return pages[kind]

    pc.RetrievePropertiesEx.side_effect = retrieve
    pc.ContinueRetrievePropertiesEx.return_value = page(vim.VirtualMachine("v2"), name="vm2")
    with vmware.VCenterConnector(CONFIG) as connector:
        data, warnings = vmware.collect_inventory(connector, "vc-a")
    first, second = data["vms"]
    assert (first.cluster, first.datacenter, first.power, first.disk_gb, first.id) == ("cl1", "DC1", "On", 2, "v1")
    assert second.host is None and second.power is None
    assert data["hosts"][0].cpu_used_pct == 25 and data["hosts"][0].memory_used_pct is None
    assert data["clusters"][0].vms == 1 and data["datastores"] == []
    assert len(warnings) == 1 and "datastores" in warnings[0]
    assert view.Destroy.call_count == 7
