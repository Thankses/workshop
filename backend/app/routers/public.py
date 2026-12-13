import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, optional_user
from app.db import get_db
from app.http import fail
from app.models import Host, Registration, SlugRedirect, Workshop
from app.catalog.workshop import registration_payload, workshop_payload

router = APIRouter()


async def _viewer(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> CurrentUser | None:
    return await optional_user(request, db)


async def _published(db: AsyncSession, slug: str) -> Workshop:
    workshop = await db.scalar(select(Workshop).where(Workshop.slug == slug))
    if workshop is None:
        redirected = await db.scalar(select(SlugRedirect).where(SlugRedirect.slug == slug))
        if redirected is not None:
            workshop = await db.get(Workshop, redirected.workshop_id)
    if workshop is None or workshop.status not in {"published", "cancelled"}:
        fail(404, "not_found", "This workshop is not published")
    return workshop


@router.get("/workshops/{slug}")
async def read_workshop(
    slug: str,
    db: AsyncSession = Depends(get_db),
    viewer: CurrentUser | None = Depends(_viewer),
) -> dict[str, object]:
    workshop = await _published(db, slug)
    return await workshop_payload(db, workshop, viewer)


@router.get("/hosts/{slug}")
async def read_host(slug: str, db: AsyncSession = Depends(get_db)) -> dict[str, object]:
    host = await db.scalar(select(Host).where(Host.slug == slug))
    if host is None:
        fail(404, "not_found", "This host is not published")
    workshop = await db.scalar(
        select(Workshop)
        .where(
            Workshop.host_id == host.id,
            Workshop.status.in_(("published", "cancelled")),
        )
        .order_by(Workshop.starts_at.desc())
    )
    if workshop is None:
        fail(404, "not_found", "This host is not published")
    payload = await workshop_payload(db, workshop, None)
    payload["came_from"] = "landing"
    return payload


@router.get("/registrations/{registration_id}")
async def read_registration(
    registration_id: str,
    db: AsyncSession = Depends(get_db),
    viewer: CurrentUser | None = Depends(_viewer),
) -> dict[str, object]:
    if viewer is None:
        fail(401, "unauthorized", "Sign in required")
    registration = await db.get(Registration, _parse_id(registration_id))
    if registration is None:
        fail(404, "not_found", "Registration not found")
    if registration.user_id != viewer.id and "admin" not in viewer.roles:
        fail(403, "forbidden", "This registration belongs to someone else")
    workshop = await db.get(Workshop, registration.workshop_id)
    if workshop is None:
        fail(404, "not_found", "Registration not found")
    host = await db.get(Host, workshop.host_id)
    if host is None:
        fail(404, "not_found", "Registration not found")
    return await registration_payload(db, registration, workshop, host)


def _parse_id(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError:
        fail(404, "not_found", "Registration not found")
