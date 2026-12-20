import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin_url import admin_href
from app.auth.accounts import require_role
from app.auth.deps import CurrentUser, require_user
from app.catalog.workshop import workshop_payload
from app.db import get_db
from app.hosting.store import (
    create_workshop,
    host_for_user,
    host_out,
    load_editor,
    save_host,
    set_status,
    summary_row,
    update_workshop,
)
from app.http import fail
from app.models import Host, Workshop

router = APIRouter()


class HostIn(BaseModel):
    name: str = ""
    headline: str = ""
    email: str = ""
    phone: str = ""
    linkedin: str = ""
    bio: str | None = None
    github: str = ""
    x: str = ""
    youtube: str = ""
    website: str = ""


class WorkshopIn(BaseModel):
    version: int | None = None
    title: str = ""
    description: str = ""
    topics: str = ""
    date: str = ""
    seats: int = 50
    starts: str = ""
    ends: str = ""
    mode: str = "in_person"
    venue: str = ""
    map_url: str = ""
    meet_url: str = ""
    language: str = "English"
    standard_rupees: int = 0
    early_rupees: int = 0
    early_ends: str = ""
    why_headline: str = ""
    why_intro: str = ""
    why: str = ""
    help_headline: str = ""
    help_intro: str = ""
    help: str = ""
    confirm_schedule: bool = False


async def current(request: Request, db: AsyncSession = Depends(get_db)) -> CurrentUser:
    return await require_user(request, db)


def _request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", ""))


def _fields(body: WorkshopIn) -> dict[str, object]:
    return body.model_dump()


async def _owned(
    db: AsyncSession,
    workshop_id: str,
    user: CurrentUser,
) -> Workshop:
    try:
        parsed = uuid.UUID(workshop_id)
    except ValueError:
        fail(404, "not_found", "This workshop is not published")
    workshop = await db.get(Workshop, parsed)
    if workshop is None:
        fail(404, "not_found", "This workshop is not published")
    host = await db.get(Host, workshop.host_id)
    if host is None:
        fail(404, "not_found", "This workshop is not published")
    if host.user_id != user.id and "admin" not in user.roles:
        fail(403, "forbidden", "You can't do that")
    return workshop


@router.post("/hosts")
async def register_host(
    body: HostIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    existing = await host_for_user(db, user.id)
    if existing is None:
        existing = await db.scalar(select(Host).where(Host.email == body.email.strip().lower()))
        if existing is not None and existing.user_id not in {None, user.id}:
            fail(409, "conflict", "That email is already a host")
        if existing is not None and existing.user_id is None:
            existing.user_id = user.id
    try:
        host = await save_host(
            db,
            actor_id=user.id,
            actor_email=user.email,
            name=body.name,
            headline=body.headline,
            email=body.email,
            phone=body.phone,
            linkedin=body.linkedin,
            added_by="self",
            request_id=_request_id(request),
            existing=existing,
            match_account=True,
        )
        await db.commit()
    except IntegrityError:
        await db.rollback()
        fail(409, "conflict", "That email is already a host")
    return {"host": await _host_body(db, host)}


async def _host_body(db: AsyncSession, host: Host) -> dict[str, object]:
    count = await db.scalar(
        select(func.count()).select_from(Workshop).where(Workshop.host_id == host.id)
    )
    return host_out(host, int(count or 0))


@router.get("/hosts/me")
async def my_host(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    host = await host_for_user(db, user.id)
    if host is None:
        fail(404, "not_found", "Register as a host first")
    return {"host": await _host_body(db, host)}


@router.patch("/hosts/me")
async def update_my_host(
    body: HostIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    host = await host_for_user(db, user.id)
    if host is None:
        fail(404, "not_found", "Register as a host first")
    try:
        saved = await save_host(
            db,
            actor_id=user.id,
            actor_email=user.email,
            name=body.name,
            headline=body.headline,
            email=body.email,
            phone=body.phone,
            linkedin=body.linkedin,
            added_by=host.added_by,
            request_id=_request_id(request),
            existing=host,
            match_account=True,
            bio=body.bio,
            github=body.github,
            x=body.x,
            youtube=body.youtube,
            website=body.website,
            fields_set=set(body.model_fields_set),
        )
        await db.commit()
    except IntegrityError:
        await db.rollback()
        fail(409, "conflict", "That email is already a host")
    return {"host": await _host_body(db, saved)}


@router.get("/hosts/me/workshops")
async def my_workshops(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    host = await host_for_user(db, user.id)
    if host is None:
        return {"workshops": []}
    rows = (
        await db.scalars(
            select(Workshop).where(Workshop.host_id == host.id).order_by(Workshop.created_at.desc())
        )
    ).all()
    return {"workshops": [summary_row(row, host) for row in rows]}


@router.post("/host/workshops")
async def create_my_workshop(
    body: WorkshopIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    host = await host_for_user(db, user.id)
    if host is None:
        fail(403, "forbidden", "Register as a host first")
    workshop = await create_workshop(
        db,
        host,
        "host",
        _fields(body),
        user.id,
        _request_id(request),
    )
    await db.commit()
    return await load_editor(db, workshop)


@router.get("/host/workshops/{workshop_id}")
async def read_my_workshop(
    workshop_id: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    workshop = await _owned(db, workshop_id, user)
    return await load_editor(db, workshop)


@router.patch("/host/workshops/{workshop_id}")
async def save_my_workshop(
    workshop_id: str,
    body: WorkshopIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    workshop = await _owned(db, workshop_id, user)
    payload = await update_workshop(db, workshop, _fields(body), user.id, _request_id(request))
    await db.commit()
    return payload


@router.post("/host/workshops/{workshop_id}/publish")
async def publish_workshop(
    workshop_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    workshop = await _owned(db, workshop_id, user)
    payload = await set_status(db, workshop, "published", user.id, _request_id(request))
    await db.commit()
    return payload


@router.post("/host/workshops/{workshop_id}/unpublish")
async def unpublish_workshop(
    workshop_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    workshop = await _owned(db, workshop_id, user)
    if workshop.status != "published":
        fail(400, "validation_error", "This workshop is not live")
    payload = await set_status(db, workshop, "draft", user.id, _request_id(request))
    await db.commit()
    return payload


@router.get("/preview/{workshop_id}")
async def preview_workshop(
    workshop_id: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    workshop = await _owned(db, workshop_id, user)
    if workshop.status not in {"draft", "cancelled", "pending_review"}:
        fail(404, "not_found", "This workshop is already live")
    payload = await workshop_payload(db, workshop, user)
    label = "Preview · Draft"
    if workshop.status == "cancelled":
        label = "Preview · Cancelled"
    elif workshop.status == "pending_review":
        label = "Preview · In review"
    payload["id"] = str(workshop.id)
    payload["preview"] = {
        "label": label,
        "edit_path": (
            admin_href("workshops", workshop.id, "edit")
            if workshop.created_by == "admin"
            else f"/host/workshops/{workshop.id}/edit"
        ),
        "can_publish": workshop.status == "draft",
    }
    payload["paths"] = {
        "landing": f"/preview/{workshop.id}",
        "register": f"/preview/{workshop.id}/register",
        "helps": f"/preview/{workshop.id}#helps",
        "share": f"/preview/{workshop.id}#share",
        "sessions": f"/preview/{workshop.id}/register#sessions",
        "faq": f"/preview/{workshop.id}/register#faq",
        "terms": f"/preview/{workshop.id}/register#terms",
        "appreciate": f"/preview/{workshop.id}/appreciate",
        "host": "/host",
    }
    return payload


def admin_only(user: CurrentUser) -> None:
    require_role(user.roles, "admin")
