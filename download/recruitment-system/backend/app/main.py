"""FastAPI application entry point: API routers + built React frontend (if present)."""
import mimetypes
import os

# روی ویندوز ماژول mimetypes نوع فایل را از رجیستری می‌خواند؛ اگر رجیستری پسوند
# .css را به text/plain مپ کرده باشد مرورگر استایل را رد می‌کند و صفحه «بدون
# گرافیک» بالا می‌آید. این overrideها نوع درست را روی هر سیستمی تضمین می‌کنند.
for _t, _e in (
    ("text/css", ".css"),
    ("application/javascript", ".js"),
    ("text/javascript", ".mjs"),
    ("image/svg+xml", ".svg"),
    ("application/json", ".json"),
    ("font/woff", ".woff"),
    ("font/woff2", ".woff2"),
    ("image/png", ".png"),
    ("image/x-icon", ".ico"),
):
    mimetypes.add_type(_t, _e)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import Base, SessionLocal, engine, ensure_lightweight_migrations
from .holdings import ensure_company_rows, seed_default_holdings
from .routers import admin, auth, checks, committee, dashboard, mobile, org, permits, reports, requests, tcg
from .seed import seed_if_empty

Base.metadata.create_all(engine)
ensure_lightweight_migrations(engine)

app = FastAPI(
    title="سامانه هوشمند مدیریت فرآیند جذب کارکنان",
    description=(
        "پیاده‌سازی الزامات و اقدامات فرآیند جذب کارکنان برای مشاغل کارشناسی و بالاتر "
        "مطابق بخشنامه مربوطه — بک‌اند FastAPI"
    ),
    version="1.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(requests.router, prefix="/api")
app.include_router(committee.router, prefix="/api")
app.include_router(permits.router, prefix="/api")
app.include_router(tcg.router, prefix="/api")
app.include_router(tcg.applicants_router, prefix="/api")
app.include_router(checks.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(org.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(mobile.router, prefix="/api")


@app.on_event("startup")
def on_startup():
    db = SessionLocal()
    try:
        seed_if_empty(db)
        ensure_company_rows(db)
        seed_default_holdings(db)
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok"}


# Serve the built React frontend (frontend/dist copied to app/static by build/deploy script)
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(STATIC_DIR) and os.path.exists(os.path.join(STATIC_DIR, "index.html")):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
