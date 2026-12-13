import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.db import get_db
from app.hosting.store import create_workshop, host_out, load_editor, save_host, summary_row
from app.http import fail
from app.models import Host, Workshop
from app.routers.hosting import HostIn, WorkshopIn, _fields, _request_id, admin_only, current

router = APIRouter()


async def _host_or_404(db: AsyncSession, host_id: str) -> Host:
    try:
        parsed = uuid.UUID(host_id)
    except ValueError:
        fail(404, "not_found", "That host was not found")
    host = await db.get(Host, parsed)
    if host is None:
        fail(404, "not_found", "That host was not found")
    return host


@router.get("/admin/summary")
async def summary(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, int]:
    admin_only(user)
    hosts = await db.scalar(select(func.count()).select_from(Host))
    live = await db.scalar(
        select(func.count()).select_from(Workshop).where(Workshop.status == "published")
    )
    total = await db.scalar(select(func.count()).select_from(Workshop))
    return {
        "hosts": int(hosts or 0),
        "live": int(live or 0),
        "other": int(total or 0) - int(live or 0),
    }


@router.get("/admin/hosts")
async def hosts(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    admin_only(user)
    rows = (await db.scalars(select(Host).order_by(Host.name))).all()
    payload: list[dict[str, object]] = []
    for host in rows:
        count = await db.scalar(
            select(func.count()).select_from(Workshop).where(Workshop.host_id == host.id)
        )
        payload.append(host_out(host, int(count or 0)))
    return {"hosts": payload}


@router.post("/admin/hosts")
async def add_host(
    body: HostIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    admin_only(user)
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
            added_by="admin",
            request_id=_request_id(request),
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
    return {"host": host_out(host)}


@router.get("/admin/hosts/{host_id}")
async def read_host(
    host_id: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    admin_only(user)
    host = await _host_or_404(db, host_id)
    count = await db.scalar(
        select(func.count()).select_from(Workshop).where(Workshop.host_id == host.id)
    )
    return {"host": host_out(host, int(count or 0))}


@router.patch("/admin/hosts/{host_id}")
async def update_host(
    host_id: str,
    body: HostIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    admin_only(user)
    host = await _host_or_404(db, host_id)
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
    return {"host": host_out(saved)}


@router.post("/admin/hosts/{host_id}/workshops")
async def host_workshop(
    host_id: str,
    body: WorkshopIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    admin_only(user)
    host = await _host_or_404(db, host_id)
    workshop = await create_workshop(
        db,
        host,
        "admin",
        _fields(body),
        user.id,
        _request_id(request),
    )
    await db.commit()
    return await load_editor(db, workshop)


@router.get("/admin/workshops")
async def workshops(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    admin_only(user)
    rows = (
        await db.execute(
            select(Workshop, Host)
            .join(Host, Host.id == Workshop.host_id)
            .order_by(Workshop.created_at.desc())
        )
    ).all()
    return {"workshops": [summary_row(workshop, host) for workshop, host in rows]}
