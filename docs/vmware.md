# VMware connector (Phase 3.1)
Read-only, and not connected to the dashboard: the web app still shows DEMO DATA only.

## Setup (Windows PowerShell)
```powershell
cd "C:\Users\Atiqur Rahman\InfraScope"
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env   # add the VCENTER_* lines from .env.example with your values
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m app.integrations.vmware            # connection test
.\.venv\Scripts\python.exe -m app.integrations.vmware --collect  # prints counts only
```
Variables already set in the shell override `.env`.

## Security
- Assign the account the built-in **Read-only** role, propagated to child objects.
- TLS is verified by default. For a private CA, set `VCENTER_CA_FILE`. Only `VCENTER_VERIFY_TLS=false` disables it (lab use).
- `.env` is plain text (ignored by Git). Restrict access to it.
- Do not enable pyVmomi or HTTP debug logging; it can expose session data.
- The collectors make no power, configuration or snapshot calls. They create and destroy temporary views.

## Troubleshooting
Python 3.13+ checks certificates more strictly, so an older or non-compliant vCenter certificate can fail even with the right CA. Replace the certificate rather than disabling verification.

## Limitations
One vCenter per configuration; not tested against a real vCenter; the timeout applies per network operation, not to the whole collection.

## Providers
`app/providers` offers `get_provider("demo")` (default) and `get_provider("vmware")`, each with `load()` returning an `InventorySnapshot`. Nothing connects until you call the VMware provider's `load()` or run the command above.

Both use the same six dataset names, but their row fields differ. The dashboard does not use providers yet; mapping live fields to the dashboard is the next step.
