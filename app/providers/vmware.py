from app.integrations.vmware import VCenterConfig, VCenterConnector, collect_inventory
from .base import InventorySnapshot

class VMwareProvider:
    """Creating this object does nothing; load() reads the configuration and connects."""
    def __init__(self, config: VCenterConfig | None = None):
        self._config = config

    def load(self) -> InventorySnapshot:
        with VCenterConnector(self._config or VCenterConfig.from_env()) as connector:
            return InventorySnapshot("vmware", False, collect_inventory(connector))
