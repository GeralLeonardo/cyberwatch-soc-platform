from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.db import user_stats
from app.dependencies import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/profile")
def profile_page(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)

    stats = user_stats(user["id"])
    initials = "".join(part[0] for part in user["full_name"].split()[:2]).upper()
    return templates.TemplateResponse(
        request,
        "profile/index.html",
        {
            "current_user": user,
            "active_page": "profile",
            "page_title": "Perfil - CyberWatch",
            "flash": request.session.pop("flash", None),
            "profile_stats": stats,
            "initials": initials,
        },
    )
