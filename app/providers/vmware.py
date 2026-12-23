from dataclasses import replace
from datetime import datetime, timezone
from app.integrations.vmware import VCenterConfig, VCenterConnector, VCenterError, collect_inventory
from .base import InventorySnapshot
from .models import MODELS, VCenter

class VMwareProvider:
    """Creating this object does nothing; load() reads the configuration and connects."""
    def __init__(self, config: VCenterConfig | list[VCenterConfig] | None = None):
        self._configs = [config] if isinstance(config, VCenterConfig) else config

    def load(self) -> InventorySnapshot:
        warnings: list[str] = []
        configs = self._configs
        if configs is None:
            configs, warnings = VCenterConfig.all_from_env()
        if not configs:
            raise ValueError(" ".join(warnings) or "No vCenter is configured.")
        data = {kind: [] for kind in MODELS}
        seen = set()
        for config in configs:
            label = config.label
            try:
                with VCenterConnector(config) as connector:
                    models, problems = collect_inventory(connector, label)
                uuid = models["vcenters"][0].instance_uuid
                if uuid and uuid in seen:
                    warnings.append(f"{label}: skipped, same vCenter as an earlier entry.")
                    continue
                seen.add(uuid)
                if problems:
                    models["vcenters"] = [replace(models["vcenters"][0], status="Partial")]
                warnings += problems
            except (VCenterError, ValueError) as exc:
                warnings.append(f"{label}: {exc}")
                models = {"vcenters": [VCenter(label, "Unavailable", 0, 0, 0, 0)]}
            except Exception as exc:  # keep other vCenters usable
                warnings.append(f"{label}: unexpected error ({type(exc).__name__}).")
                models = {"vcenters": [VCenter(label, "Unavailable", 0, 0, 0, 0)]}
            for kind, items in models.items():
                data[kind] += [item.to_row() for item in items]
        return InventorySnapshot("vmware", False, data, warnings,
                                 datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
