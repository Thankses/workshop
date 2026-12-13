import hashlib
import logging
import secrets
import uuid
from datetime import timedelta

from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.accounts import now
from app.db import session_ttl_seconds
from app.models import Session, User

logger = logging.getLogger("thankses.auth")

CACHE_PREFIX = "thankses:session:"


def hash_secret(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


async def start_session(session: AsyncSession, user: User) -> tuple[str, int]:
    secret = secrets.token_urlsafe(32)
    ttl = session_ttl_seconds()
    row = Session(
        user_id=user.id,
        secret_hash=hash_secret(secret),
        expires_at=now() + timedelta(seconds=ttl),
    )
    session.add(row)
    await session.flush()
    return secret, ttl


async def remember(redis: Redis, secret: str, user_id: uuid.UUID, ttl: int) -> None:
    try:
        await redis.set(CACHE_PREFIX + hash_secret(secret), str(user_id), ex=ttl)
    except RedisError:
        logger.warning("session cache was not written")


async def forget(redis: Redis, secret_hash: str) -> None:
    try:
        await redis.delete(CACHE_PREFIX + secret_hash)
    except RedisError:
        logger.warning("session cache was not cleared")


async def open_session(session: AsyncSession, secret: str) -> tuple[User, Session] | None:
    row = await session.scalar(select(Session).where(Session.secret_hash == hash_secret(secret)))
    if row is None or row.revoked_at is not None or row.expires_at <= now():
        return None
    user = await session.get(User, row.user_id)
    if user is None or user.deleted_at is not None:
        return None
    return user, row


async def revoke_all(session: AsyncSession, redis: Redis, user_id: uuid.UUID) -> None:
    rows = (
        await session.scalars(
            select(Session).where(Session.user_id == user_id, Session.revoked_at.is_(None))
        )
    ).all()
    moment = now()
    for row in rows:
        row.revoked_at = moment
        await forget(redis, row.secret_hash)
