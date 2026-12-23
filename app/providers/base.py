from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class InventorySnapshot:
    source: str
    is_demo: bool
    data: dict[str, list[dict]]  # vcenters, hosts, clusters, vms, datastores, networks

class InventoryProvider(Protocol):
    def load(self) -> InventorySnapshot: ...
