import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException
from app.core.config import settings
from app.exporters import reports
from app.services.inventory import get_inventory, summary

BASE = Path(__file__).parent
PAGES = {"vms": "Virtual machines", "hosts": "ESXi hosts", "clusters": "Clusters",
         "datastores": "Datastores", "vcenters": "vCenters", "networks": "Networks"}

app = FastAPI(title=settings.name, version="0.1.0")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")
templates.env.globals.update(app_name=settings.name, pages=PAGES, sheets=list(reports.SHEETS))

def render(request: Request, name: str, status: int = 200, **ctx):
    return templates.TemplateResponse(request, name, ctx, status_code=status)

def download(body: bytes, filename: str, media: str) -> Response:
    return Response(body, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})

@app.get("/health")
def health():
    return {"status": "ok", "mode": "demo"}

@app.get("/")
def dashboard(request: Request):
    return render(request, "dashboard.html", s=summary(), stores=get_inventory()["datastores"])

@app.get("/inventory/{kind}")
def inventory(request: Request, kind: str):
    if kind not in PAGES:
        raise HTTPException(404, "That inventory page does not exist.")
    return render(request, "table.html", kind=kind, title=PAGES[kind], rows=get_inventory()[kind])

@app.get("/export/excel")
def excel():
    return download(reports.to_xlsx(), "InfraScope_DEMO.xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.get("/export/csv.zip")
def csv_zip():
    return download(reports.to_zip(), "InfraScope_DEMO_CSV.zip", "application/zip")

@app.get("/export/csv/{name}")
def csv_one(name: str):
    if name not in reports.SHEETS:
        raise HTTPException(404, "That report does not exist.")
    return download(reports.to_csv(name), f"DEMO_{name}.csv", "text/csv; charset=utf-8")

@app.exception_handler(HTTPException)
def http_error(request: Request, exc: HTTPException):
    return render(request, "error.html", exc.status_code, code=exc.status_code, message=exc.detail)

@app.exception_handler(Exception)
def server_error(request: Request, exc: Exception):
    logging.getLogger("infrascope").error("Unhandled error", exc_info=exc)
    return render(request, "error.html", 500, code=500, message="Something failed. Check the console log.")
