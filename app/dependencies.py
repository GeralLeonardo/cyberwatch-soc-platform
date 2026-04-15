from __future__ import annotations

from fastapi import Request
from fastapi.responses import RedirectResponse

from app.db import get_user_by_id


def get_current_user(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return get_user_by_id(int(user_id))


def require_user(request: Request):
    user = get_current_user(request)
    if user:
        return user
    return RedirectResponse(url="/login", status_code=303)
