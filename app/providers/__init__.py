"""Inventory providers. Demo is the default; live access happens only when load() is called."""
from .base import InventoryProvider, InventorySnapshot
from .demo import DemoProvider
from .vmware import VMwareProvider

PROVIDERS = {"demo": DemoProvider, "vmware": VMwareProvider}

def get_provider(name: str = "demo") -> InventoryProvider:
    if name not in PROVIDERS:
        raise ValueError(f"Unknown provider: {name}")
    return PROVIDERS[name]()
