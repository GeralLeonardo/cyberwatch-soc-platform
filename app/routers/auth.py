from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.db import create_user, email_exists, get_user_by_login, username_exists, verify_password
from app.dependencies import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def render_auth_template(request: Request, template_name: str, context: dict):
    base_context = {
        "request": request,
        "current_user": get_current_user(request),
        "flash": request.session.pop("flash", None),
        "values": {},
        "error": None,
    }
    base_context.update(context)
    return templates.TemplateResponse(request, template_name, base_context)


@router.get("/login")
def login_page(request: Request):
    if get_current_user(request):
        return RedirectResponse("/dashboard", status_code=303)
    return render_auth_template(
        request,
        "auth/login.html",
        {"active_page": "login", "page_title": "Login - CyberWatch"},
    )


@router.post("/login")
def login_action(
    request: Request,
    login: str = Form(...),
    password: str = Form(...),
):
    user = get_user_by_login(login)
    if not user or not verify_password(password, user["password_hash"]):
        return render_auth_template(
            request,
            "auth/login.html",
            {
                "active_page": "login",
                "page_title": "Login - CyberWatch",
                "values": {"login": login},
                "error": "Credenciales invalidas. Verifica tu correo, usuario y contrasena.",
            },
        )

    request.session["user_id"] = user["id"]
    request.session["flash"] = {"category": "success", "message": "Sesion iniciada correctamente."}
    return RedirectResponse("/dashboard", status_code=303)


@router.get("/register")
def register_page(request: Request):
    if get_current_user(request):
        return RedirectResponse("/dashboard", status_code=303)
    return render_auth_template(
        request,
        "auth/register.html",
        {"active_page": "register", "page_title": "Registro - CyberWatch"},
    )


@router.post("/register")
def register_action(
    request: Request,
    full_name: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
):
    normalized_username = username.strip().lower()
    values = {"full_name": full_name, "username": normalized_username, "email": email}
    if len(normalized_username) < 3:
        return render_auth_template(
            request,
            "auth/register.html",
            {
                "active_page": "register",
                "page_title": "Registro - CyberWatch",
                "values": values,
                "error": "El usuario debe tener al menos 3 caracteres.",
            },
        )

    if not normalized_username.replace("_", "").replace(".", "").isalnum():
        return render_auth_template(
            request,
            "auth/register.html",
            {
                "active_page": "register",
                "page_title": "Registro - CyberWatch",
                "values": values,
                "error": "El usuario solo puede contener letras, numeros, punto y guion bajo.",
            },
        )

    if username_exists(normalized_username):
        return render_auth_template(
            request,
            "auth/register.html",
            {
                "active_page": "register",
                "page_title": "Registro - CyberWatch",
                "values": values,
                "error": "Ese nombre de usuario ya existe.",
            },
        )

    if email_exists(email):
        return render_auth_template(
            request,
            "auth/register.html",
            {
                "active_page": "register",
                "page_title": "Registro - CyberWatch",
                "values": values,
                "error": "Ese correo ya esta registrado en la plataforma.",
            },
        )

    if password != confirm_password:
        return render_auth_template(
            request,
            "auth/register.html",
            {
                "active_page": "register",
                "page_title": "Registro - CyberWatch",
                "values": values,
                "error": "Las contrasenas no coinciden.",
            },
        )

    if len(password) < 8:
        return render_auth_template(
            request,
            "auth/register.html",
            {
                "active_page": "register",
                "page_title": "Registro - CyberWatch",
                "values": values,
                "error": "La contrasena debe tener al menos 8 caracteres.",
            },
        )

    try:
        user_id = create_user(full_name, normalized_username, email, password)
    except sqlite3.IntegrityError:
        return render_auth_template(
            request,
            "auth/register.html",
            {
                "active_page": "register",
                "page_title": "Registro - CyberWatch",
                "values": values,
                "error": "No se pudo crear la cuenta porque el correo o el usuario ya existen.",
            },
        )

    request.session["flash"] = {
        "category": "success",
        "message": "Cuenta creada correctamente. Ahora inicia sesion con tus credenciales.",
    }
    return RedirectResponse("/login", status_code=303)


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    request.session["flash"] = {"category": "success", "message": "Sesion cerrada correctamente."}
    return RedirectResponse("/login", status_code=303)
