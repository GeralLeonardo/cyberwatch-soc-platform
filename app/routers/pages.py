from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from app.db import get_connection
from app.dependencies import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def get_flash(request: Request):
    flash = request.session.pop("flash", None)
    return flash


@router.get("/")
def landing(request: Request):
    current_user = get_current_user(request)
    with get_connection() as conn:
        users = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
        pending = conn.execute(
            "SELECT COUNT(*) AS count FROM incidents WHERE status != 'Resuelto'"
        ).fetchone()["count"]
        resolved = conn.execute(
            "SELECT COUNT(*) AS count FROM incidents WHERE status = 'Resuelto'"
        ).fetchone()["count"]

    return templates.TemplateResponse(
        request,
        "landing.html",
        {
            "current_user": current_user,
            "active_page": "inicio",
            "page_title": "CyberWatch SOC Platform",
            "flash": get_flash(request),
            "totals": {"users": users, "pending": pending, "resolved": resolved},
        },
    )
