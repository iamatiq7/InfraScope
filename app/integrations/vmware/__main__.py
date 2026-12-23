"""Connection test: python -m app.integrations.vmware [--collect]"""
import sys
from dotenv import load_dotenv
from . import VCenterConfig, VCenterConnector, VCenterError, collect_inventory

def main() -> int:
    load_dotenv()
    configs, errors = VCenterConfig.all_from_env()
    for error in errors:
        print(f"Error: {error}", file=sys.stderr)
    if not configs:
        print("Error: no vCenter is configured.", file=sys.stderr)
        return 1
    failed = bool(errors)
    for config in configs:
        try:
            with VCenterConnector(config) as connector:
                print(f"{config.label}: connected to {connector.content.about.fullName}")
                if "--collect" in sys.argv:
                    data, warnings = collect_inventory(connector, config.label)
                    print({kind: len(items) for kind, items in data.items()})
                    for warning in warnings:
                        print(f"Warning: {warning}", file=sys.stderr)
        except VCenterError as exc:
            failed = True
            print(f"{config.label}: {exc}", file=sys.stderr)
    return int(failed)

if __name__ == "__main__":
    sys.exit(main())
