# InfraScope
Open-source multi-vCenter VMware vSphere infrastructure inventory and reporting tool.

**Phase 1 uses fictional DEMO DATA only. It does not connect to VMware.**

## Windows setup (CMD, Python 3.10+)
    cd /d "C:\Users\Atiqur Rahman\InfraScope"
    py -m venv .venv
    .venv\Scripts\activate.bat
    python -m pip install -r requirements.txt
    copy .env.example .env
    python run.py

Open http://127.0.0.1:8000

## Tests
    python -m pytest -v

See docs/phase1.md for limitations and next steps. Licensed under MIT (see LICENSE).
