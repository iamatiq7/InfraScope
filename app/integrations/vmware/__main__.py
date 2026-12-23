"""Connection test: python -m app.integrations.vmware [--collect]"""
import sys
from dotenv import load_dotenv
from . import VCenterConfig, VCenterConnector, VCenterError, collect_inventory

def main() -> int:
    load_dotenv()
    try:
        connector = VCenterConnector(VCenterConfig.from_env())
        info = connector.test_connection()
        print(f"Connected: {info['name']}")
        if "--collect" in sys.argv:
            with connector:
                for kind, rows in collect_inventory(connector).items():
                    print(f"{kind}: {len(rows)}")
    except (ValueError, VCenterError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
