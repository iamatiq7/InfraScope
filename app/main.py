import logging
import secrets
import threading
from urllib.parse import parse_qs
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, Response
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException
from app.core.config import settings
from app.exporters import reports
from app.providers import get_provider
from app.providers.models import MODELS, columns
from app.services.inventory import summary

BASE = Path(__file__).parent
PAGES = {"vms": "Virtual machines", "hosts": "ESXi hosts", "clusters": "Clusters",
         "datastores": "Datastores", "vcenters": "vCenters", "networks": "Networks"}

app = FastAPI(title=settings.name, version="0.4.0")
if settings.host in ("127.0.0.1", "localhost"):  # blocks DNS rebinding
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
TOKEN = secrets.token_urlsafe(32)  # CSRF protection for the two POST actions
collecting = threading.Lock()
app.state.live = None  # last live snapshot, kept in memory only

def current():
    return app.state.live or get_provider("demo").load()
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")
templates.env.globals.update(app_name=settings.name, pages=PAGES, sheets=list(reports.SHEETS))

def render(request: Request, name: str, status: int = 200, **ctx):
    ctx.setdefault("snap", current())
    ctx.update(token=TOKEN)
    return templates.TemplateResponse(request, name, ctx, status_code=status)

def download(body: bytes, filename: str, media: str) -> Response:
    return Response(body, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})

@app.get("/health")
def health():
    return {"status": "ok", "mode": "live" if app.state.live else "demo"}

@app.get("/")
def dashboard(request: Request):
    snap = current()
    return render(request, "dashboard.html", snap=snap, s=summary(snap.data), inv=snap.data)

@app.get("/inventory/{kind}")
def inventory(request: Request, kind: str):
    if kind not in PAGES:
        raise HTTPException(404, "That inventory page does not exist.")
    snap = current()
    data = snap.data[kind]
    header = list(data[0]) if data else columns(MODELS[kind])
    return render(request, "table.html", snap=snap, kind=kind, title=PAGES[kind], header=header, rows=data)

async def check_token(request: Request):
    form = parse_qs((await request.body()).decode(errors="ignore"))
    if not secrets.compare_digest(form.get("token", [""])[0].encode(), TOKEN.encode()):
        raise HTTPException(403, "This page has expired. Reload it and try again.")

@app.post("/live/collect")
async def collect(request: Request):
    await check_token(request)
    if not collecting.acquire(blocking=False):
        raise HTTPException(409, "A collection is already running.")
    try:
        app.state.live = await run_in_threadpool(get_provider("vmware").load)
    except ValueError as exc:
        raise HTTPException(400, f"{exc} See docs/vmware.md.")
    finally:
        collecting.release()
    return RedirectResponse("/", status_code=303)

@app.post("/live/demo")
async def show_demo(request: Request):
    await check_token(request)
    app.state.live = None
    return RedirectResponse("/", status_code=303)

def mode() -> str:
    return "LIVE" if app.state.live else "DEMO"

@app.get("/export/excel")
def excel():
    return download(reports.to_xlsx(current()), f"InfraScope_{mode()}.xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.get("/export/csv.zip")
def csv_zip():
    return download(reports.to_zip(current()), f"InfraScope_{mode()}_CSV.zip", "application/zip")

@app.get("/export/csv/{name}")
def csv_one(name: str):
    if name not in reports.SHEETS:
        raise HTTPException(404, "That report does not exist.")
    return download(reports.to_csv(name, current()), f"{mode()}_{name}.csv", "text/csv; charset=utf-8")

@app.exception_handler(HTTPException)
def http_error(request: Request, exc: HTTPException):
    return render(request, "error.html", exc.status_code, code=exc.status_code, message=exc.detail)

@app.exception_handler(Exception)
def server_error(request: Request, exc: Exception):
    logging.getLogger("infrascope").error("Unhandled error", exc_info=exc)
    return render(request, "error.html", 500, code=500, message="Something failed. Check the console log.")
