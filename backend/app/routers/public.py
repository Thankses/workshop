import logging
import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, optional_user
from app.auth.rate_limit import allow_thanks
from app.catalog.workshop import registration_payload, workshop_payload
from app.config import get_settings
from app.db import get_db
from app.http import fail
from app.models import Host, Registration, SlugRedirect, Thanks, Workshop
from app.net import client_ip, guest_ip_hash

router = APIRouter()
logger = logging.getLogger("thankses.thanks")

ALLOWED_CHIPS = {
    "Clear explanations",
    "Practical demos",
    "Patient",
    "Great Q&A",
    "Helpful starter kit",
    "Actionable tips",
}


class ThanksIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    message: str = Field(default="", max_length=200)
    chips: list[str] = Field(default_factory=list, max_length=6)
    gift: str | None = Field(default=None, max_length=16)
    amount_paise: int | None = Field(default=None, ge=1)
    monthly: bool = False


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
async def read_host(
    slug: str,
    db: AsyncSession = Depends(get_db),
    viewer: CurrentUser | None = Depends(_viewer),
) -> dict[str, object]:
    host, workshop = await _published_host(db, slug)
    payload = await workshop_payload(db, workshop, viewer)
    payload["came_from"] = "landing"
    return payload


@router.post("/hosts/{slug}/thanks")
async def send_thanks(
    slug: str,
    body: ThanksIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    viewer: CurrentUser | None = Depends(_viewer),
) -> dict[str, str]:
    settings = get_settings()
    ip = client_ip(request, settings)
    await allow_thanks(request.app.state.redis, ip)
    if body.monthly or (body.gift is not None and body.gift.strip()):
        fail(503, "not_ready", "Appreciation gifts could not be started")
    host, _workshop = await _published_host(db, slug)
    chips = [chip for chip in body.chips if chip in ALLOWED_CHIPS]
    thanks = Thanks(
        host_id=host.id,
        user_id=viewer.id if viewer is not None else None,
        rating=body.rating,
        message=body.message.strip()[:200],
        chips=chips,
        kind="free",
        status="confirmed",
        guest_ip_hash=None if viewer is not None else guest_ip_hash(ip, settings),
    )
    db.add(thanks)
    await db.commit()
    logger.info("thanks recorded host=%s id=%s", host.slug, thanks.id)
    return {"id": str(thanks.id), "status": "confirmed"}


async def _published_host(db: AsyncSession, slug: str) -> tuple[Host, Workshop]:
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
    return host, workshop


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
