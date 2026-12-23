from dataclasses import dataclass, field
from typing import Protocol

@dataclass(frozen=True)
class InventorySnapshot:
    source: str
    is_demo: bool
    data: dict[str, list[dict]]  # vcenters, hosts, clusters, vms, datastores, networks
    warnings: list[str] = field(default_factory=list)
    collected_at: str | None = None

class InventoryProvider(Protocol):
    def load(self) -> InventorySnapshot: ...
