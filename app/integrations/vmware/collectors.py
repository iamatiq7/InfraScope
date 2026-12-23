"""Read-only collectors using the PropertyCollector (batched, few round trips)."""
from pyVmomi import vim, vmodl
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

def _gb(value):
    return None if value is None else round(value / 1024**3, 1)

def _collect(content) -> dict[str, list[dict]]:
    about = content.about
    clusters = _fetch(content, vim.ClusterComputeResource, ["name", "host"])
    hosts = _fetch(content, vim.HostSystem, [
        "name", "parent", "runtime.connectionState", "config.product.version",
        "summary.hardware.numCpuCores", "summary.hardware.memorySize",
        "summary.quickStats.overallCpuUsage", "summary.quickStats.overallMemoryUsage"])
    vms = _fetch(content, vim.VirtualMachine, [
        "name", "runtime.powerState", "runtime.host", "config.guestFullName",
        "config.hardware.numCPU", "config.hardware.memoryMB", "config.template"])
    stores = _fetch(content, vim.Datastore, [
        "name", "summary.type", "summary.capacity", "summary.freeSpace", "summary.accessible"])
    networks = _fetch(content, vim.Network, ["name"])
    cluster_names = {obj: p.get("name") for obj, p in clusters}
    host_names = {obj: p.get("name") for obj, p in hosts}
    return {
        "vcenters": [{"name": about.fullName, "version": about.version, "build": about.build,
                      "instance_uuid": about.instanceUuid}],
        "hosts": [{"name": p.get("name"), "cluster": cluster_names.get(p.get("parent")),
                   "state": p.get("runtime.connectionState"), "version": p.get("config.product.version"),
                   "cpu_cores": p.get("summary.hardware.numCpuCores"),
                   "memory_gb": _gb(p.get("summary.hardware.memorySize")),
                   "cpu_used_mhz": p.get("summary.quickStats.overallCpuUsage"),
                   "memory_used_mb": p.get("summary.quickStats.overallMemoryUsage")} for _, p in hosts],
        "clusters": [{"name": p.get("name"), "hosts": len(p.get("host", []))} for _, p in clusters],
        "vms": [{"name": p.get("name"), "power_state": p.get("runtime.powerState"),
                 "host": host_names.get(p.get("runtime.host")), "guest_os": p.get("config.guestFullName"),
                 "vcpu": p.get("config.hardware.numCPU"), "memory_mb": p.get("config.hardware.memoryMB"),
                 "template": p.get("config.template")} for _, p in vms],
        "datastores": [{"name": p.get("name"), "type": p.get("summary.type"),
                        "capacity_gb": _gb(p.get("summary.capacity")), "free_gb": _gb(p.get("summary.freeSpace")),
                        "accessible": p.get("summary.accessible")} for _, p in stores],
        "networks": [{"name": p.get("name"), "type": type(obj).__name__.split(".")[-1]} for obj, p in networks],
    }

def collect_inventory(connector: VCenterConnector) -> dict[str, list[dict]]:
    content = connector.content
    try:
        return _collect(content)
    except Exception as exc:
        raise translate(exc) from None
