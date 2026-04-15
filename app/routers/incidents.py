from __future__ import annotations

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.db import create_incident, delete_incident, get_incident, list_incidents, update_incident
from app.dependencies import get_current_user

router = APIRouter(prefix="/incidents")
templates = Jinja2Templates(directory="app/templates")

CATEGORIES = ["Malware", "Phishing", "Acceso no autorizado", "Comportamiento sospechoso"]
SEVERITIES = ["Baja", "Media", "Alta", "Critica"]
STATUSES = ["Pendiente", "En analisis", "Contencion", "Resuelto"]


def incident_form_context(**kwargs):
    base = {
        "categories": CATEGORIES,
        "severities": SEVERITIES,
        "statuses": STATUSES,
        "values": {},
        "error": None,
    }
    base.update(kwargs)
    return base


@router.get("")
def incidents_page(
    request: Request,
    q: str = "",
    severity: str = "",
    status: str = "",
    category: str = "",
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)

    incidents = list_incidents(q=q, severity=severity, status=status, category=category)
    return templates.TemplateResponse(
        request,
        "incidents/list.html",
        {
            "current_user": user,
            "active_page": "incidents",
            "page_title": "Incidentes - CyberWatch",
            "flash": request.session.pop("flash", None),
            "incidents": incidents,
            "filters": {"q": q, "severity": severity, "status": status, "category": category},
            "categories": CATEGORIES,
            "severities": SEVERITIES,
            "statuses": STATUSES,
        },
    )


@router.get("/create")
def create_incident_page(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        request,
        "incidents/form.html",
        {
            "current_user": user,
            "active_page": "create_incident",
            "page_title": "Crear incidente - CyberWatch",
            "flash": request.session.pop("flash", None),
            **incident_form_context(mode="create", form_action="/incidents/create", incident=None),
        },
    )


@router.post("/create")
def create_incident_action(
    request: Request,
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    severity: str = Form(...),
    status: str = Form(...),
    event_date: str = Form(...),
    notes: str = Form(""),
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)

    values = {
        "title": title,
        "description": description,
        "category": category,
        "severity": severity,
        "status": status,
        "event_date": event_date,
        "notes": notes,
    }
    if not title.strip() or not description.strip():
        return templates.TemplateResponse(
            request,
            "incidents/form.html",
            {
                "current_user": user,
                "active_page": "create_incident",
                "page_title": "Crear incidente - CyberWatch",
                "flash": None,
                **incident_form_context(
                    mode="create",
                    form_action="/incidents/create",
                    incident=None,
                    values=values,
                    error="Titulo y descripcion son obligatorios.",
                ),
            },
        )

    create_incident(values, user["id"])
    request.session["flash"] = {"category": "success", "message": "Incidente creado correctamente."}
    return RedirectResponse("/incidents", status_code=303)


@router.get("/{incident_id}/edit")
def edit_incident_page(request: Request, incident_id: int):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)
    incident = get_incident(incident_id)
    if not incident:
        request.session["flash"] = {"category": "error", "message": "Incidente no encontrado."}
        return RedirectResponse("/incidents", status_code=303)
    if incident["created_by"] != user["id"]:
        request.session["flash"] = {
            "category": "error",
            "message": "No puedes editar incidentes creados por otro usuario.",
        }
        return RedirectResponse("/incidents", status_code=303)

    return templates.TemplateResponse(
        request,
        "incidents/form.html",
        {
            "current_user": user,
            "active_page": "incidents",
            "page_title": "Editar incidente - CyberWatch",
            "flash": request.session.pop("flash", None),
            **incident_form_context(
                mode="edit",
                form_action=f"/incidents/{incident_id}/edit",
                incident=incident,
                values=incident,
            ),
        },
    )


@router.post("/{incident_id}/edit")
def edit_incident_action(
    request: Request,
    incident_id: int,
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    severity: str = Form(...),
    status: str = Form(...),
    event_date: str = Form(...),
    notes: str = Form(""),
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)
    incident = get_incident(incident_id)
    if not incident:
        request.session["flash"] = {"category": "error", "message": "Incidente no encontrado."}
        return RedirectResponse("/incidents", status_code=303)
    if incident["created_by"] != user["id"]:
        request.session["flash"] = {
            "category": "error",
            "message": "No puedes editar incidentes creados por otro usuario.",
        }
        return RedirectResponse("/incidents", status_code=303)

    values = {
        "title": title,
        "description": description,
        "category": category,
        "severity": severity,
        "status": status,
        "event_date": event_date,
        "notes": notes,
    }
    update_incident(incident_id, values)
    request.session["flash"] = {"category": "success", "message": "Incidente actualizado correctamente."}
    return RedirectResponse("/incidents", status_code=303)


@router.post("/{incident_id}/delete")
def delete_incident_action(request: Request, incident_id: int):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)
    incident = get_incident(incident_id)
    if not incident:
        request.session["flash"] = {"category": "error", "message": "Incidente no encontrado."}
        return RedirectResponse("/incidents", status_code=303)
    if incident["created_by"] != user["id"]:
        request.session["flash"] = {
            "category": "error",
            "message": "No puedes eliminar incidentes creados por otro usuario.",
        }
        return RedirectResponse("/incidents", status_code=303)
    delete_incident(incident_id)
    request.session["flash"] = {"category": "success", "message": "Incidente eliminado correctamente."}
    return RedirectResponse("/incidents", status_code=303)
