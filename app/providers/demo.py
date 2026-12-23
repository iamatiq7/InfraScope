from app.services.inventory import get_inventory
from .base import InventorySnapshot

class DemoProvider:
    def load(self) -> InventorySnapshot:
        return InventorySnapshot("demo", True, get_inventory())
