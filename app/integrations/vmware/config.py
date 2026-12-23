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

    @classmethod
    def from_env(cls) -> "VCenterConfig":
        env = os.environ.get
        return cls(host=env("VCENTER_HOST", "").strip(), username=env("VCENTER_USERNAME", ""),
                   password=env("VCENTER_PASSWORD", ""), port=int(env("VCENTER_PORT") or 443),
                   timeout=int(env("VCENTER_TIMEOUT") or 30),
                   verify_tls=env("VCENTER_VERIFY_TLS", "true").strip().lower() != "false",
                   ca_file=env("VCENTER_CA_FILE") or None)
