# Changelog

## 0.4.0 - 2026-12-23
- Live, read-only inventory in the dashboard and exports, collected only on request.
- Multiple vCenters, datacenter names, VM storage, warnings for partial failures.
- Spreadsheet formula escaping and protection for the POST actions.

## 0.3.0 - 2026-12-22
- Added a read-only VMware connector and inventory collectors (not yet used by the dashboard), with mocked tests.
- Added demo and VMware inventory providers.

## 0.2.0 - 2026-12-22
- Redesigned dashboard: linked summary cards, four visualizations, status labels, grouped sidebar.
- Added demo host CPU and memory utilization (also in the host page and vHost export) and a datastore count.
- Switched the test client dependency to `httpx2`, pinned `starlette`, and required Python 3.11+.

## 0.1.0 - 2026-12-22
- Demo MVP: dashboard, inventory pages, XLSX and CSV/ZIP export, tests.
