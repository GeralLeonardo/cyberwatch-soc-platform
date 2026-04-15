from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.db import incident_stats, user_stats
from app.dependencies import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/dashboard")
def dashboard_page(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)

    stats = incident_stats()
    personal = user_stats(user["id"])
    return templates.TemplateResponse(
        request,
        "dashboard/index.html",
        {
            "current_user": user,
            "active_page": "dashboard",
            "page_title": "Dashboard - CyberWatch",
            "flash": request.session.pop("flash", None),
            "stats": stats,
            "personal": personal,
        },
    )
