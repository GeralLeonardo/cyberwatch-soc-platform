from __future__ import annotations

import os

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.routers import auth, dashboard, incidents, pages, profile

app = FastAPI(title="CyberWatch SOC Platform")
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("CYBERWATCH_SECRET_KEY", "cyberwatch-dev-secret-key"),
    same_site="lax",
    https_only=False,
)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth.router)
app.include_router(pages.router)
app.include_router(dashboard.router)
app.include_router(incidents.router)
app.include_router(profile.router)


@app.on_event("startup")
def startup_event() -> None:
    init_db()
