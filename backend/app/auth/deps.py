import uuid
from dataclasses import dataclass

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.accounts import roles_for
from app.auth.sessions import open_session
from app.config import get_settings
from app.http import fail


@dataclass(frozen=True)
class CurrentUser:
    id: uuid.UUID
    email: str
    name: str
    phone_e164: str | None
    roles: list[str]


async def optional_user(request: Request, db: AsyncSession) -> CurrentUser | None:
    settings = get_settings()
    secret = request.cookies.get(settings.session_cookie_name, "")
    if not secret:
        return None
    opened = await open_session(db, secret)
    if opened is None:
        return None
    user, _session = opened
    roles = await roles_for(db, user.id)
    return CurrentUser(
        id=user.id,
        email=user.email,
        name=user.name,
        phone_e164=user.phone_e164,
        roles=roles,
    )


async def require_user(request: Request, db: AsyncSession) -> CurrentUser:
    user = await optional_user(request, db)
    if user is None:
        fail(401, "unauthorized", "Sign in required")
    return user
