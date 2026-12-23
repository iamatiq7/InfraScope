"""Serializable inventory models. Column titles match the demo data used by the dashboard."""
from dataclasses import dataclass, field, fields

def col(title):
    return field(default=None, metadata={"col": title})

def columns(model) -> list[str]:
    return [f.metadata["col"] for f in fields(model)]

class Model:
    def to_row(self) -> dict:
        return {f.metadata["col"]: getattr(self, f.name) for f in fields(self)}

@dataclass(frozen=True)
class VCenter(Model):
    name: str = col("vCenter")
    status: str = col("Status")
    datacenters: int = col("Datacenters")
    clusters: int = col("Clusters")
    hosts: int = col("Hosts")
    vms: int = col("VMs")
    instance_uuid: str | None = col("Instance UUID")

@dataclass(frozen=True)
class Host(Model):
    name: str = col("Host")
    cluster: str | None = col("Cluster")
    datacenter: str | None = col("Datacenter")
    vcenter: str = col("vCenter")
    cpu_cores: int | None = col("CPU Cores")
    memory_gb: float | None = col("Memory GB")
    version: str | None = col("Version")
    state: str | None = col("State")
    cpu_used_pct: int | None = col("CPU Used %")
    memory_used_pct: int | None = col("Memory Used %")
    cpu_ghz: float | None = col("CPU GHz")
    id: str = col("ID")

@dataclass(frozen=True)
class VM(Model):
    name: str = col("VM")
    power: str | None = col("Power")
    guest_os: str | None = col("Guest OS")
    vcpu: int | None = col("vCPU")
    memory_gb: float | None = col("Memory GB")
    disk_gb: float | None = col("Disk GB")
    host: str | None = col("Host")
    cluster: str | None = col("Cluster")
    datacenter: str | None = col("Datacenter")
    vcenter: str = col("vCenter")
    id: str = col("ID")

@dataclass(frozen=True)
class Cluster(Model):
    name: str = col("Cluster")
    datacenter: str | None = col("Datacenter")
    vcenter: str = col("vCenter")
    hosts: int = col("Hosts")
    vms: int = col("VMs")
    id: str = col("ID")

@dataclass(frozen=True)
class Datastore(Model):
    name: str = col("Datastore")
    vcenter: str = col("vCenter")
    type: str | None = col("Type")
    capacity_gb: float | None = col("Capacity GB")
    used_gb: float | None = col("Used GB")
    free_gb: float | None = col("Free GB")
    id: str = col("ID")

@dataclass(frozen=True)
class Network(Model):
    vcenter: str = col("vCenter")
    name: str = col("Network")
    type: str | None = col("Type")
    id: str = col("ID")

MODELS = {"vcenters": VCenter, "hosts": Host, "clusters": Cluster, "vms": VM,
          "datastores": Datastore, "networks": Network}
