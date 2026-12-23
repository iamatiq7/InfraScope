# InfraScope

**InfraScope** is an open-source multi-vCenter VMware vSphere infrastructure inventory and reporting tool designed to simplify infrastructure visibility, inventory management, and reporting.

The project aims to provide an RVTools-style reporting experience through a web-based interface, with support for multiple VMware vCenter environments.

## Project Status

**Current Phase:** Phase 1 – Initial MVP

**Current Data Source:** Fictional DEMO DATA only.

> Important: Phase 1 does not connect to VMware vCenter or ESXi hosts. All inventory information is generated using sample demo data.

## Features

- Web-based infrastructure dashboard.
- Multi-vCenter inventory overview.
- VMware vSphere inventory pages:
  - Virtual Machines
  - ESXi Hosts
  - Clusters
  - Datastores
  - Networks
  - vCenters
- Inventory search and filtering.
- Excel (XLSX) report export.
- CSV report export.
- ZIP export containing CSV reports.
- Demo inventory for testing and development.

## Dashboard

Summary cards link to the inventory pages. Charts show VM power state, VMs per vCenter, host CPU and memory utilization, and datastore utilization (warning at 70%, critical at 85%). All values are DEMO DATA; host utilization figures are fixed samples, not measurements.

## Technology Stack

- **Language:** Python
- **Backend:** FastAPI
- **Frontend:** HTML, CSS, JavaScript, Jinja2
- **Excel Reporting:** openpyxl
- **Testing:** Pytest
- **Future VMware Integration:** pyVmomi

## Project Structure

```text
InfraScope/
├── app/
│   ├── core/
│   ├── exporters/
│   ├── services/
│   ├── static/
│   ├── templates/
│   └── main.py
├── docs/
│   └── phase1.md
├── tests/
│   └── test_app.py
├── .env.example
├── .gitignore
├── CHANGELOG.md
├── LICENSE
├── README.md
├── pytest.ini
├── requirements.txt
└── run.py
```

## Requirements

- Windows 10/11, Linux, or macOS.
- Python 3.11 or newer.
- Git.

## Installation on Windows

### 1. Clone the repository

```powershell
git clone https://github.com/iamatiq7/InfraScope.git
cd InfraScope
```

### 2. Create a virtual environment

```powershell
py -m venv .venv
```

### 3. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 5. Configure environment variables

```powershell
Copy-Item .env.example .env
```

### 6. Start InfraScope

```powershell
python run.py
```

Open the application in your browser:

**http://127.0.0.1:8000**

## Running Tests

Run the automated test suite:

```powershell
python -m pytest tests -v
```

## Roadmap

### Phase 1 – Initial MVP
- [x] Basic FastAPI application.
- [x] Demo VMware inventory.
- [x] Dashboard and inventory pages.
- [x] Excel export.
- [x] CSV and ZIP export.
- [x] Initial automated tests.

### Phase 2 – UI and Reporting Improvements
- [x] Dashboard improvements and visualizations.
- [ ] Advanced inventory filters.
- [ ] Customizable reports.
- [ ] Improved Excel formatting.

### Phase 3 – VMware Integration
- [ ] pyVmomi integration.
- [ ] Multiple vCenter connections.
- [ ] Live vSphere inventory collection.
- [ ] Secure credential management.
- [ ] Connection and collection status monitoring.

### Phase 4 – Advanced Reporting
- [ ] Comprehensive RVTools-style reports.
- [ ] Additional inventory details.
- [ ] Scheduled reporting.
- [ ] Advanced export options.

### Phase 5 – Production Readiness
- [ ] Improved security.
- [ ] Error handling and logging.
- [ ] Performance optimization.
- [ ] Expanded automated testing.
- [ ] Documentation improvements.

## Documentation

See the `docs/` directory for development documentation, implementation details, limitations, and future plans.

## Contributing

Contributions are welcome!

If you want to contribute:

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Run the tests.
5. Submit a Pull Request.

Please ensure your contributions are relevant, tested, and properly documented.

## License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

## Author

**GitHub:** [@iamatiq7](https://github.com/iamatiq7)

---

InfraScope is an independent open-source project built to make VMware infrastructure inventory and reporting easier.

## Live VMware inventory

The app starts on DEMO DATA. Click **Collect live inventory** to load a read-only snapshot from your configured vCenters. See [docs/vmware.md](docs/vmware.md).
