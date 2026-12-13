from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.accounts import now, profile, roles_for
from app.auth.cookies import clear_session_cookie
from app.auth.deps import CurrentUser, require_user
from app.auth.sessions import revoke_all
from app.auth.values import normalize_phone
from app.config import get_settings
from app.db import get_db
from app.http import fail
from app.models import AuditLog, Host, Registration, Subscription, Thanks, User, Workshop

router = APIRouter()


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    phone_e164: str | None = None


class DeleteIn(BaseModel):
    confirm: str


async def current(request: Request, db: AsyncSession = Depends(get_db)) -> CurrentUser:
    return await require_user(request, db)


@router.get("/me")
async def me(user: CurrentUser = Depends(current)) -> dict[str, object]:
    return {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "phone_e164": user.phone_e164,
        "roles": user.roles,
    }


@router.patch("/me")
async def update_me(
    body: ProfileIn,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    try:
        phone = normalize_phone(body.phone_e164)
    except ValueError:
        fail(
            422,
            "invalid",
            "Check the highlighted fields",
            {"phone_e164": "Use a phone number with a country code, like +91"},
        )
    row = await db.get(User, user.id)
    if row is None or row.deleted_at is not None:
        fail(401, "unauthorized", "Sign in required")
    row.name = body.name.strip()
    row.phone_e164 = phone
    await db.commit()
    roles = await roles_for(db, row.id)
    return profile(row, roles)


@router.get("/me/registrations")
async def registrations(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    rows = (
        await db.execute(
            select(Registration, Workshop.title)
            .join(Workshop, Workshop.id == Registration.workshop_id)
            .where(Registration.user_id == user.id)
            .order_by(Registration.created_at.desc())
            .limit(50)
        )
    ).all()
    return {
        "registrations": [
            {
                "id": str(registration.id),
                "workshop_id": str(registration.workshop_id),
                "title": title,
                "plan": registration.plan,
                "status": registration.status,
                "amount_paise": registration.amount_paise,
                "seat_number": registration.seat_number,
            }
            for registration, title in rows
        ]
    }


@router.get("/me/thanks")
async def thanks(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    rows = (
        await db.execute(
            select(Thanks, Host.name)
            .join(Host, Host.id == Thanks.host_id)
            .where(Thanks.user_id == user.id)
            .order_by(Thanks.created_at.desc())
            .limit(50)
        )
    ).all()
    return {
        "thanks": [
            {
                "id": str(item.id),
                "host_id": str(item.host_id),
                "host_name": host_name,
                "rating": item.rating,
                "kind": item.kind,
                "status": item.status,
            }
            for item, host_name in rows
        ]
    }


@router.get("/me/subscriptions")
async def subscriptions(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    rows = (
        await db.execute(
            select(Subscription, Host.name)
            .join(Host, Host.id == Subscription.host_id)
            .where(Subscription.user_id == user.id)
            .order_by(Subscription.created_at.desc())
            .limit(50)
        )
    ).all()
    return {
        "subscriptions": [
            {
                "id": str(item.id),
                "host_id": str(item.host_id),
                "host_name": host_name,
                "status": item.status,
                "plan_amount_paise": item.plan_amount_paise,
            }
            for item, host_name in rows
        ]
    }


@router.post("/me/export", status_code=202)
async def export_account(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, str]:
    db.add(
        AuditLog(
            actor_id=user.id,
            action="account.export",
            entity="user",
            diff={"user_id": str(user.id)},
            request_id=getattr(request.state, "request_id", None),
        )
    )
    await db.commit()
    return {"status": "queued"}


@router.post("/me/delete")
async def delete_account(
    body: DeleteIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, str]:
    if body.confirm != "delete":
        fail(422, "invalid", "Check the highlighted fields", {"confirm": "Type delete to confirm"})
    row = await db.get(User, user.id)
    if row is None or row.deleted_at is not None:
        fail(401, "unauthorized", "Sign in required")
    row.deleted_at = now()
    row.name = "Deleted account"
    row.phone_e164 = None
    db.add(
        AuditLog(
            actor_id=user.id,
            action="account.delete",
            entity="user",
            diff={"user_id": str(user.id)},
            request_id=getattr(request.state, "request_id", None),
        )
    )
    await revoke_all(db, request.app.state.redis, row.id)
    await db.commit()
    clear_session_cookie(response, get_settings())
    return {"status": "closed"}
