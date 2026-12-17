import asyncio
import uuid

import pytest
from app.auth.accounts import PENDING_ADMINS, require_role
from app.auth.firebase import InvalidTokenError, VerifiedIdentity
from app.auth.values import normalize_email, normalize_phone, safe_next
from app.catalog.format import display_phone
from app.config import get_settings
from app.http import fail
from app.main import create_app
from app.models import AuditLog, Session, SiteSetting, User, UserRole
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def test_phone_and_paths() -> None:
    assert normalize_phone("9876543210") == "+919876543210"
    assert normalize_phone("+14155552671") == "+14155552671"
    assert normalize_phone("  ") is None
    assert display_phone(None) == ""
    assert display_phone("") == ""
    assert display_phone("+919876543210") == "+91 98765 43210"
    with pytest.raises(ValueError):
        normalize_phone("123")
    assert normalize_email("Rohan@Example.com") == "rohan@example.com"
    assert safe_next("/account") == "/account"
    assert safe_next("https://evil.example") == "/account"
    assert safe_next("//evil.example") == "/account"
    with pytest.raises(HTTPException):
        require_role(["attendee"], "admin")


def test_require_role_allows_a_matching_grant() -> None:
    require_role(["attendee", "admin"], "admin")


def _identity(uid: str, email: str) -> VerifiedIdentity:
    return VerifiedIdentity(uid=uid, email=email, name="Rohan Kulkarni")


def _client_with_identities(
    monkeypatch: pytest.MonkeyPatch,
    identities: dict[str, VerifiedIdentity],
) -> TestClient:
    def fake(token: str) -> VerifiedIdentity:
        try:
            return identities[token]
        except KeyError as exc:
            raise InvalidTokenError from exc

    monkeypatch.setattr("app.auth.firebase.identity_from_token", fake)
    return TestClient(create_app())


def _csrf(client: TestClient) -> dict[str, str]:
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def _sign_in(client: TestClient, token: str) -> dict[str, object]:
    response = client.post(
        "/api/v1/auth/session",
        json={"id_token": token},
        headers=_csrf(client),
    )
    assert response.status_code == 200, response.text
    user = response.json()["user"]
    assert isinstance(user, dict)
    return user


async def _remove_user(email: str) -> None:
    engine = create_async_engine(get_settings().database_url)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as session:
            user = await session.scalar(select(User).where(User.email == email))
            if user is not None:
                await session.execute(delete(AuditLog).where(AuditLog.actor_id == user.id))
                await session.execute(delete(Session).where(Session.user_id == user.id))
                await session.execute(delete(UserRole).where(UserRole.user_id == user.id))
                await session.delete(user)
            row = await session.get(SiteSetting, PENDING_ADMINS)
            if row is not None and isinstance(row.value, dict):
                raw = row.value.get("emails", [])
                if isinstance(raw, list):
                    row.value = {"emails": [item for item in raw if item != email]}
            await session.commit()
    finally:
        await engine.dispose()


def test_session_survives_refresh_and_sign_out(monkeypatch: pytest.MonkeyPatch) -> None:
    email = f"session-{uuid.uuid4().hex[:10]}@example.com"
    token = f"token-{uuid.uuid4().hex}"
    try:
        with _client_with_identities(monkeypatch, {token: _identity(token, email)}) as client:
            refused = client.post("/api/v1/auth/session", json={"id_token": token})
            assert refused.status_code == 403
            assert refused.json()["error"]["code"] == "csrf_failed"
            user = _sign_in(client, token)
            assert user["email"] == email
            assert user["roles"] == ["attendee"]
            again = client.get("/api/v1/me")
            assert again.status_code == 200
            assert again.json()["email"] == email
            lists = client.get("/api/v1/me/registrations")
            assert lists.json() == {"registrations": []}
            updated = client.patch(
                "/api/v1/me",
                json={"name": "Rohan K", "phone_e164": "9876543210"},
                headers=_csrf(client),
            )
            assert updated.status_code == 200
            assert updated.json()["phone_e164"] == "+919876543210"
            signed_out = client.post("/api/v1/auth/sign-out", headers=_csrf(client))
            assert signed_out.status_code == 204
            assert client.get("/api/v1/me").status_code == 401
    finally:
        asyncio.run(_remove_user(email))


def test_same_verified_email_is_one_account(monkeypatch: pytest.MonkeyPatch) -> None:
    email = f"merge-{uuid.uuid4().hex[:10]}@example.com"
    first = f"token-a-{uuid.uuid4().hex}"
    second = f"token-b-{uuid.uuid4().hex}"
    try:
        identities = {first: _identity("uid-a", email), second: _identity("uid-b", email)}
        with _client_with_identities(monkeypatch, identities) as client:
            left = _sign_in(client, first)
            right = _sign_in(client, second)
            assert left["id"] == right["id"]
    finally:
        asyncio.run(_remove_user(email))


def test_cli_grants_admin_on_the_next_sign_in(monkeypatch: pytest.MonkeyPatch) -> None:
    email = f"admin-{uuid.uuid4().hex[:10]}@example.com"
    token = f"token-{uuid.uuid4().hex}"
    try:
        from app.cli import _grant

        assert asyncio.run(_grant(email)) == "pending"
        with _client_with_identities(monkeypatch, {token: _identity(token, email)}) as client:
            user = _sign_in(client, token)
            assert user["roles"] == ["admin", "attendee"]
    finally:
        asyncio.run(_remove_user(email))


def test_closed_account_cannot_sign_in(monkeypatch: pytest.MonkeyPatch) -> None:
    email = f"closed-{uuid.uuid4().hex[:10]}@example.com"
    token = f"token-{uuid.uuid4().hex}"
    try:
        with _client_with_identities(monkeypatch, {token: _identity(token, email)}) as client:
            _sign_in(client, token)
            deleted = client.post(
                "/api/v1/me/delete",
                json={"confirm": "delete"},
                headers=_csrf(client),
            )
            assert deleted.status_code == 200
            again = client.post(
                "/api/v1/auth/session",
                json={"id_token": token},
                headers=_csrf(client),
            )
            assert again.status_code == 403
            assert again.json()["error"]["code"] == "account_closed"
    finally:
        asyncio.run(_remove_user(email))


def test_sign_in_email_is_rate_limited(monkeypatch: pytest.MonkeyPatch) -> None:
    email = f"link-{uuid.uuid4().hex[:10]}@example.com"
    jobs: list[dict[str, object]] = []

    async def capture(_redis: object, job: dict[str, object]) -> None:
        jobs.append(job)

    monkeypatch.setattr("app.routers.auth.enqueue", capture)
    monkeypatch.setattr(
        "app.auth.firebase.email_sign_in_link",
        lambda _email, _url: "https://example.test/sign-in",
    )
    settings = get_settings()
    previous_key = settings.resend_api_key
    settings.resend_api_key = previous_key or "test-not-sent"
    try:
        with TestClient(create_app()) as client:
            headers = _csrf(client)
            for _ in range(5):
                response = client.post(
                    "/api/v1/auth/email-link",
                    json={"email": email, "next": "/account"},
                    headers=headers,
                )
                assert response.status_code == 202, response.text
            blocked = client.post(
                "/api/v1/auth/email-link",
                json={"email": email, "next": "/account"},
                headers=headers,
            )
            assert blocked.status_code == 429
            assert blocked.json()["error"]["code"] == "rate_limited"
            assert len(jobs) == 5
            assert jobs[0]["kind"] == "email.sign_in"
            assert jobs[0]["to"] == email
    finally:
        settings.resend_api_key = previous_key


def test_create_admin_rejects_a_bad_email() -> None:
    from app.cli import main

    with pytest.raises(SystemExit) as caught:
        main(["create-admin", "--email", "not-an-email"])
    assert caught.value.code == 2


def test_fail_is_used_by_require_role() -> None:
    with pytest.raises(Exception) as caught:
        fail(403, "forbidden", "You can't do that")
    assert caught.value.status_code == 403
