# VMware integration (Phase 3.2)
Read-only. The app starts on DEMO DATA and contacts vCenter only when you click **Collect live inventory** or run the command below.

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
Snapshots are held in memory and lost on restart; not tested against a real vCenter; the timeout applies per network operation, not to the whole collection.


## Live dashboard
1. Put your settings in `.env` (`VCENTER_*`, and `VCENTER_1_*` onwards for more vCenters), then restart the app.
2. Open the dashboard and click **Collect live inventory**. The page waits until collection ends.
3. Pages and exports then use that snapshot. **Show demo data** switches back.

A failed vCenter or category appears as a warning; totals then cover only what was collected.

- Rows are identified by vCenter plus `ID`, so equal names do not collide.
- `Disk GB` is provisioned storage (committed plus uncommitted). VM templates are excluded.
- CPU and memory percentages come from vCenter quick statistics at collection time.
- The app has no sign-in: everyone using this running instance sees the same snapshot. Keep it on `127.0.0.1`.
