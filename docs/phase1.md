# Phase 1 notes
## Known limitations
- Demo data only; no VMware connection, database or history.
- No authentication or HTTPS. Keep it bound to 127.0.0.1.
- Search, filter, sort and paging run in the browser; large inventories need server-side paging.
- Spreadsheet formula escaping is not implemented; add it before exporting real names.

## Phase 2 recommendations
1. Define a data-provider interface with demo and pyVmomi implementations.
2. Use a read-only vCenter account, verify TLS and keep credentials out of Git.
3. Store snapshots (SQLite first) and collect in the background.
4. Add authentication, formula escaping and server-side paging.
