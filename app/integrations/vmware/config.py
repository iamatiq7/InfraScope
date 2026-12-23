import os
from dataclasses import dataclass, field

@dataclass(frozen=True)
class VCenterConfig:
    host: str
    username: str = field(repr=False)
    password: str = field(repr=False)
    port: int = 443
    timeout: int = 30
    verify_tls: bool = True
    ca_file: str | None = None

    def __post_init__(self):
        if not (self.host and self.username and self.password):
            raise ValueError("Set VCENTER_HOST, VCENTER_USERNAME and VCENTER_PASSWORD.")
        if not 0 < self.port < 65536 or self.timeout <= 0:
            raise ValueError("VCENTER_PORT must be 1-65535 and VCENTER_TIMEOUT above 0.")

    @property
    def label(self) -> str:
        return self.host if self.port == 443 else f"{self.host}:{self.port}"

    @classmethod
    def from_env(cls, prefix: str = "VCENTER_") -> "VCenterConfig":
        def env(key, default=""):
            return os.environ.get(prefix + key, default)
        return cls(host=env("HOST").strip(), username=env("USERNAME"), password=env("PASSWORD"),
                   port=int(env("PORT") or 443), timeout=int(env("TIMEOUT") or 30),
                   verify_tls=env("VERIFY_TLS", "true").strip().lower() != "false",
                   ca_file=env("CA_FILE") or None)

    @classmethod
    def all_from_env(cls) -> tuple[list["VCenterConfig"], list[str]]:
        """Reads VCENTER_* plus VCENTER_1_* to VCENTER_20_*; bad entries become warnings."""
        configs, errors = {}, []
        for prefix in ["VCENTER_"] + [f"VCENTER_{i}_" for i in range(1, 21)]:
            if not os.environ.get(prefix + "HOST", "").strip():
                continue
            try:
                config = cls.from_env(prefix)
                configs[config.label.lower()] = config
            except ValueError:
                errors.append(f"{prefix}*: incomplete or invalid settings; skipped.")
        return list(configs.values()), errors
