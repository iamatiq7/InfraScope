"""Read-only collectors using the PropertyCollector (batched, few round trips)."""
from pyVmomi import vim, vmodl
from app.providers import models as m
from .connector import VCenterConnector, translate

def _fetch(content, kind, paths) -> list[tuple]:
    pc = vmodl.query.PropertyCollector
    view = content.viewManager.CreateContainerView(content.rootFolder, [kind], True)
    try:
        traversal = pc.TraversalSpec(name="view", path="view", skip=False, type=vim.view.ContainerView)
        spec = pc.FilterSpec(objectSet=[pc.ObjectSpec(obj=view, skip=True, selectSet=[traversal])],
                             propSet=[pc.PropertySpec(type=kind, pathSet=paths)])
        result = content.propertyCollector.RetrievePropertiesEx([spec], pc.RetrieveOptions())
        rows = []
        while result:
            rows += [(o.obj, {p.name: p.val for p in o.propSet or []}) for o in result.objects]
            result = (content.propertyCollector.ContinueRetrievePropertiesEx(result.token)
                      if result.token else None)
        return rows
    finally:
        view.Destroy()  # removes only the temporary view created above

QUERIES = {
    "datacenters": (vim.Datacenter, ["name"]),
    "folders": (vim.Folder, ["parent"]),
    "compute": (vim.ComputeResource, ["name", "parent"]),
    "hosts": (vim.HostSystem, ["name", "parent", "runtime.connectionState", "runtime.inMaintenanceMode",
                               "config.product.version", "summary.hardware.numCpuCores",
                               "summary.hardware.cpuMhz", "summary.hardware.memorySize",
                               "summary.quickStats.overallCpuUsage", "summary.quickStats.overallMemoryUsage"]),
    "vms": (vim.VirtualMachine, ["name", "runtime.powerState", "runtime.host", "config.guestFullName",
                                 "config.hardware.numCPU", "config.hardware.memoryMB", "config.template",
                                 "summary.storage.committed", "summary.storage.uncommitted"]),
    "datastores": (vim.Datastore, ["name", "parent", "summary.type", "summary.capacity",
                                   "summary.freeSpace", "summary.accessible"]),
    "networks": (vim.Network, ["name"]),
}
POWER = {"poweredOn": "On", "poweredOff": "Off", "suspended": "Suspended"}

def _gb(value):
    return None if value is None else round(value / 1024**3, 1)

def _pct(used, total):
    return None if used is None or not total else min(100, round(100 * used / total))

def collect_inventory(connector: VCenterConnector, label: str) -> tuple[dict, list[str]]:
    content = connector.content
    try:
        about = content.about
    except Exception as exc:
        raise translate(exc) from None
    raw, warnings = {}, []
    for key, (kind, paths) in QUERIES.items():
        try:
            raw[key] = dict(_fetch(content, kind, paths))
        except Exception as exc:
            raw[key] = {}
            warnings.append(f"{label}: {key} could not be collected. {translate(exc)}")

    def datacenter(obj):
        for _ in range(20):  # walk up the folder tree
            if obj in raw["datacenters"]:
                return raw["datacenters"][obj].get("name")
            node = raw["folders"].get(obj) or raw["compute"].get(obj) or raw["datastores"].get(obj)
            obj = node.get("parent") if node else None
            if obj is None:
                break
        return None

    hosts = {}
    for obj, p in raw["hosts"].items():
        parent = p.get("parent")
        cores, mhz = p.get("summary.hardware.numCpuCores"), p.get("summary.hardware.cpuMhz")
        memory = p.get("summary.hardware.memorySize")
        used_mb = p.get("summary.quickStats.overallMemoryUsage")
        connection = p.get("runtime.connectionState")
        state = ("Maintenance" if p.get("runtime.inMaintenanceMode")
                 else "Connected" if connection == "connected" else connection)
        total_mhz = cores * mhz if cores and mhz else None
        cluster = (raw["compute"].get(parent, {}).get("name")
                   if isinstance(parent, vim.ClusterComputeResource) else None)
        hosts[obj] = m.Host(p.get("name"), cluster, datacenter(parent), label, cores, _gb(memory),
                            p.get("config.product.version"), state,
                            _pct(p.get("summary.quickStats.overallCpuUsage"), total_mhz),
                            _pct(None if used_mb is None else used_mb * 1024**2, memory),
                            round(total_mhz / 1000, 1) if total_mhz else None, obj._moId)
    vms = []
    for obj, p in raw["vms"].items():
        if p.get("config.template"):
            continue
        host = hosts.get(p.get("runtime.host"))
        memory, committed = p.get("config.hardware.memoryMB"), p.get("summary.storage.committed")
        disk = None if committed is None else committed + (p.get("summary.storage.uncommitted") or 0)
        vms.append(m.VM(p.get("name"), POWER.get(p.get("runtime.powerState")), p.get("config.guestFullName"),
                        p.get("config.hardware.numCPU"), None if memory is None else round(memory / 1024, 1),
                        _gb(disk), host and host.name, host and host.cluster, host and host.datacenter,
                        label, obj._moId))
    clusters = []
    for obj, p in raw["compute"].items():
        if not isinstance(obj, vim.ClusterComputeResource):
            continue
        members = {h._moId for h, hp in raw["hosts"].items() if hp.get("parent") == obj}
        member_names = {hosts[h].name for h in hosts if h._moId in members}
        clusters.append(m.Cluster(p.get("name"), datacenter(obj), label, len(members),
                                  sum(v.host in member_names for v in vms), obj._moId))
    stores = []
    for obj, p in raw["datastores"].items():
        ok = p.get("summary.accessible", True)
        capacity = _gb(p.get("summary.capacity")) if ok else None
        free = _gb(p.get("summary.freeSpace")) if ok else None
        used = None if capacity is None or free is None else round(capacity - free, 1)
        stores.append(m.Datastore(p.get("name"), label, p.get("summary.type"), capacity, used, free, obj._moId))
    data = {
        "vcenters": [m.VCenter(label, "Connected", len(raw["datacenters"]), len(clusters), len(hosts),
                               len(vms), about.instanceUuid)],
        "hosts": list(hosts.values()), "clusters": clusters, "vms": vms, "datastores": stores,
        "networks": [m.Network(label, p.get("name"), type(o).__name__.split(".")[-1], o._moId)
                     for o, p in raw["networks"].items()],
    }
    return data, warnings
