import hashlib
import hmac
import logging
import secrets
import uuid
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, Response
from firebase_admin.exceptions import FirebaseError
from pydantic import BaseModel, Field
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import firebase
from app.auth.accounts import deleted, ensure_password_admin, now, profile, roles_for, upsert_user
from app.auth.cookies import clear_session_cookie, set_csrf_cookie, set_session_cookie
from app.auth.firebase import AuthNotConfiguredError, InvalidTokenError
from app.auth.rate_limit import allow_admin_login, allow_sign_in_email
from app.auth.sessions import forget, hash_secret, open_session, remember, start_session
from app.auth.values import normalize_email, safe_next
from app.config import get_settings
from app.db import get_db, session_ttl_seconds
from app.http import fail
from app.queue import enqueue

logger = logging.getLogger("thankses.auth")
router = APIRouter()


class SessionIn(BaseModel):
    id_token: str = Field(min_length=20, max_length=8192)


class EmailLinkIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    next: str | None = None


class AdminIn(BaseModel):
    username: str = Field(min_length=1, max_length=320)
    password: str = Field(min_length=1, max_length=200)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded.strip():
        return forwarded.split(",")[0].strip() or "unknown"
    if request.client is None:
        return "unknown"
    return request.client.host


@router.get("/auth/csrf")
async def csrf(request: Request, response: Response) -> dict[str, str]:
    settings = get_settings()
    token = request.cookies.get(settings.csrf_cookie_name) or secrets.token_urlsafe(32)
    set_csrf_cookie(response, settings, token, session_ttl_seconds())
    return {"csrf_token": token}


@router.post("/auth/session")
async def create_session(
    body: SessionIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    try:
        identity = firebase.identity_from_token(body.id_token)
    except AuthNotConfiguredError:
        fail(503, "auth_unavailable", "Sign-in is not configured")
    except InvalidTokenError:
        fail(401, "invalid_token", "That sign-in could not be verified")
    user = await upsert_user(db, identity)
    if deleted(user):
        fail(403, "account_closed", "This account is closed")
    secret, ttl = await start_session(db, user)
    roles = await roles_for(db, user.id)
    body_out = profile(user, roles)
    await db.commit()
    redis: Redis = request.app.state.redis
    await remember(redis, secret, user.id, ttl)
    settings = get_settings()
    set_session_cookie(response, settings, secret, ttl)
    csrf_token = request.cookies.get(settings.csrf_cookie_name) or secrets.token_urlsafe(32)
    set_csrf_cookie(response, settings, csrf_token, ttl)
    logger.info("session created")
    return {"user": body_out}


def _same_secret(given: str, expected: str) -> bool:
    if not expected:
        return False
    return hmac.compare_digest(
        hashlib.sha256(given.encode()).digest(),
        hashlib.sha256(expected.encode()).digest(),
    )


def _admin_ids(username: str, email: str) -> set[str]:
    found: set[str] = set()
    if username.strip():
        found.add(username.strip().casefold())
    if email.strip():
        found.add(email.strip().casefold())
    return found


@router.post("/auth/admin")
async def admin_sign_in(
    body: AdminIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    settings = get_settings()
    if not settings.admin_password or not settings.admin_email.strip():
        fail(503, "not_ready", "Admin sign-in is not configured")
    await allow_admin_login(request.app.state.redis, _client_ip(request))
    username = body.username.strip().casefold()
    known = _admin_ids(settings.admin_username, settings.admin_email)
    password_ok = _same_secret(body.password, settings.admin_password)
    if username not in known or not password_ok:
        fail(401, "invalid_login", "Check the admin id and password")
    try:
        user = await ensure_password_admin(db, settings.admin_email, settings.admin_name)
    except ValueError:
        fail(503, "not_ready", "Admin sign-in is not configured")
    if deleted(user):
        fail(403, "account_closed", "This account is closed")
    secret, ttl = await start_session(db, user)
    roles = await roles_for(db, user.id)
    body_out = profile(user, roles)
    await db.commit()
    await remember(request.app.state.redis, secret, user.id, ttl)
    set_session_cookie(response, settings, secret, ttl)
    csrf_token = request.cookies.get(settings.csrf_cookie_name) or secrets.token_urlsafe(32)
    set_csrf_cookie(response, settings, csrf_token, ttl)
    logger.info("admin session created")
    return {"user": body_out}


@router.post("/auth/sign-out", status_code=204)
async def sign_out(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> None:
    settings = get_settings()
    secret = request.cookies.get(settings.session_cookie_name, "")
    if secret:
        opened = await open_session(db, secret)
        if opened is not None:
            _user, row = opened
            row.revoked_at = now()
            await db.commit()
            await forget(request.app.state.redis, row.secret_hash)
        else:
            await forget(request.app.state.redis, hash_secret(secret))
    clear_session_cookie(response, settings)


@router.post("/auth/email-link", status_code=202)
async def email_link(body: EmailLinkIn, request: Request) -> dict[str, str]:
    settings = get_settings()
    if not settings.resend_api_key:
        fail(503, "email_unavailable", "Email sign-in is not configured")
    try:
        email = normalize_email(body.email)
    except ValueError:
        fail(422, "invalid", "Check the highlighted fields", {"email": "Enter a valid email"})
    redis: Redis = request.app.state.redis
    await allow_sign_in_email(redis, email, _client_ip(request))
    next_path = safe_next(body.next)
    continue_url = (
        f"{settings.public_app_url.rstrip('/')}/signin/finish?next={quote(next_path, safe='')}"
    )
    try:
        link = firebase.email_sign_in_link(email, continue_url)
    except AuthNotConfiguredError:
        fail(503, "auth_unavailable", "Sign-in is not configured")
    except FirebaseError:
        logger.info("sign-in link was not created")
        fail(503, "email_unavailable", "Email sign-in is not available right now")
    await enqueue(
        redis,
        {
            "kind": "email.sign_in",
            "idempotency_key": str(uuid.uuid4()),
            "to": email,
            "link": link,
        },
    )
    logger.info("sign-in email queued")
    return {"status": "queued"}
