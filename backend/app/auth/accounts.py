import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.firebase import VerifiedIdentity
from app.auth.values import normalize_email
from app.models import AuditLog, SiteSetting, User, UserRole

PENDING_ADMINS = "pending_admin_emails"


def profile(user: User, roles: list[str]) -> dict[str, object]:
    return {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "phone_e164": user.phone_e164,
        "roles": roles,
    }


async def roles_for(session: AsyncSession, user_id: uuid.UUID) -> list[str]:
    rows = await session.scalars(select(UserRole.role).where(UserRole.user_id == user_id))
    return sorted(rows.all())


async def _ensure_role(session: AsyncSession, user_id: uuid.UUID, role: str) -> None:
    existing = await session.scalar(
        select(UserRole).where(UserRole.user_id == user_id, UserRole.role == role)
    )
    if existing is None:
        session.add(UserRole(user_id=user_id, role=role))


async def _pending_emails(session: AsyncSession) -> tuple[SiteSetting | None, list[str]]:
    row = await session.get(SiteSetting, PENDING_ADMINS)
    emails: list[str] = []
    if row is not None and isinstance(row.value, dict):
        raw = row.value.get("emails", [])
        if isinstance(raw, list):
            emails = [str(item).lower() for item in raw if isinstance(item, str)]
    return row, emails


async def _take_pending_admin(session: AsyncSession, email: str) -> bool:
    row, emails = await _pending_emails(session)
    if email not in emails:
        return False
    remaining = [item for item in emails if item != email]
    if row is None:
        return False
    row.value = {"emails": remaining}
    return True


async def upsert_user(session: AsyncSession, identity: VerifiedIdentity) -> User:
    user = await session.scalar(select(User).where(User.firebase_uid == identity.uid))
    if user is None:
        user = await session.scalar(select(User).where(func.lower(User.email) == identity.email))
        if user is None:
            name = identity.name or identity.email.split("@", 1)[0]
            user = User(
                firebase_uid=identity.uid,
                email=identity.email,
                email_verified=True,
                name=name[:80],
            )
            session.add(user)
            await session.flush()
        else:
            user.firebase_uid = identity.uid
            user.email = identity.email
            user.email_verified = True
    else:
        user.email = identity.email
        user.email_verified = True
        if user.name.strip() == "" and identity.name:
            user.name = identity.name[:80]
    if user.deleted_at is not None:
        return user
    await _ensure_role(session, user.id, "attendee")
    if await _take_pending_admin(session, identity.email):
        await _ensure_role(session, user.id, "admin")
        session.add(
            AuditLog(
                actor_id=None,
                action="grant_admin",
                entity="user",
                diff={"user_id": str(user.id), "role": "admin"},
            )
        )
    await session.flush()
    return user


async def ensure_password_admin(session: AsyncSession, email: str, name: str) -> User:
    normalized = normalize_email(email)
    user = await session.scalar(select(User).where(func.lower(User.email) == normalized))
    if user is None:
        user = await session.scalar(select(User).where(User.firebase_uid == "env:admin"))
    if user is None:
        user = User(
            firebase_uid="env:admin",
            email=normalized,
            email_verified=True,
            name=(name.strip() or "Admin")[:80],
        )
        session.add(user)
        await session.flush()
    else:
        user.email = normalized
        user.email_verified = True
        if name.strip():
            user.name = name.strip()[:80]
    if user.deleted_at is not None:
        return user
    await _ensure_role(session, user.id, "attendee")
    already = await session.scalar(
        select(UserRole).where(UserRole.user_id == user.id, UserRole.role == "admin")
    )
    await _ensure_role(session, user.id, "admin")
    if already is None:
        session.add(
            AuditLog(
                actor_id=None,
                action="grant_admin",
                entity="user",
                diff={"user_id": str(user.id), "role": "admin"},
            )
        )
    await session.flush()
    return user


async def grant_admin(session: AsyncSession, email: str) -> str:
    normalized = normalize_email(email)
    user = await session.scalar(select(User).where(func.lower(User.email) == normalized))
    if user is None:
        row, emails = await _pending_emails(session)
        if normalized not in emails:
            emails.append(normalized)
        payload: dict[str, object] = {"emails": emails}
        if row is None:
            session.add(SiteSetting(key=PENDING_ADMINS, value=payload))
        else:
            row.value = payload
        return "pending"
    await _ensure_role(session, user.id, "attendee")
    await _ensure_role(session, user.id, "admin")
    session.add(
        AuditLog(
            actor_id=None,
            action="grant_admin",
            entity="user",
            diff={"user_id": str(user.id), "role": "admin"},
        )
    )
    return "granted"


def require_role(roles: list[str], role: str) -> None:
    from app.http import fail

    if role not in roles:
        fail(403, "forbidden", "You can't do that")


def deleted(user: User) -> bool:
    return user.deleted_at is not None


def now() -> datetime:
    return datetime.now(UTC)
