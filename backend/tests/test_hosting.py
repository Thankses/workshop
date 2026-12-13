import uuid

import pytest
from app.auth.firebase import InvalidTokenError, VerifiedIdentity
from app.config import get_settings
from app.hosting.fields import (
    EARLY_DATE,
    EARLY_LOWER,
    EMAIL_INVALID,
    END_AFTER_START,
    HOST_REQUIRED,
    MEET_LINK,
    VENUE_REQUIRED,
    WORKSHOP_REQUIRED,
    slug_of,
    validate_host,
    validate_workshop,
)
from app.main import create_app
from app.models import AuditLog, Host, Session, User, UserRole, Workshop
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def test_slug_and_validation_messages() -> None:
    assert slug_of("Master Excel for your first job") == "master-excel-for-your-first-job"
    assert len(slug_of("x" * 80)) <= 40
    assert validate_host("", "a@b.co", "9876543210") == HOST_REQUIRED
    assert validate_host("Meera Nair", "not-an-email", "9876543210") == EMAIL_INVALID
    empty = {"title": "", "date": "", "starts": "", "ends": ""}
    assert validate_workshop(empty) == WORKSHOP_REQUIRED
    fields = {
        "title": "Excel",
        "date": "2026-12-20",
        "starts": "10:00",
        "ends": "09:00",
        "mode": "online",
        "standard_rupees": 249,
        "early_rupees": 199,
        "early_ends": "2026-12-10",
        "seats": 40,
        "meet_url": "",
        "map_url": "",
        "venue": "",
        "description": "",
        "topics": "",
    }
    assert validate_workshop(fields) == END_AFTER_START
    fields["ends"] = "13:00"
    fields["mode"] = "in_person"
    assert validate_workshop(fields) == VENUE_REQUIRED
    fields["venue"] = "Indiranagar"
    fields["early_rupees"] = 300
    assert validate_workshop(fields) == EARLY_LOWER
    fields["early_rupees"] = 199
    fields["early_ends"] = "2026-12-21"
    assert validate_workshop(fields) == EARLY_DATE
    fields["early_ends"] = "2026-12-10"
    fields["mode"] = "online"
    fields["meet_url"] = "https://example.com/room"
    assert validate_workshop(fields) == MEET_LINK
    fields["meet_url"] = "https://meet.google.com/abc-defg-hij"
    assert validate_workshop(fields) is None


def _client(monkeypatch: pytest.MonkeyPatch, token: str, email: str) -> TestClient:
    identity = VerifiedIdentity(uid=token, email=email, name="Meera Nair")

    def fake(value: str) -> VerifiedIdentity:
        if value != token:
            raise InvalidTokenError
        return identity

    monkeypatch.setattr("app.auth.firebase.identity_from_token", fake)
    return TestClient(create_app())


def _csrf(client: TestClient) -> dict[str, str]:
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    token = response.json()["csrf_token"]
    assert isinstance(token, str)
    return {"X-CSRF-Token": token}


async def _remove(email: str) -> None:
    engine = create_async_engine(get_settings().database_url)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as session:
            user = await session.scalar(select(User).where(User.email == email))
            if user is None:
                return
            host = await session.scalar(select(Host).where(Host.user_id == user.id))
            if host is not None:
                await session.execute(delete(Workshop).where(Workshop.host_id == host.id))
                await session.execute(delete(Host).where(Host.id == host.id))
            await session.execute(delete(AuditLog).where(AuditLog.actor_id == user.id))
            await session.execute(delete(Session).where(Session.user_id == user.id))
            await session.execute(delete(UserRole).where(UserRole.user_id == user.id))
            await session.delete(user)
            await session.commit()
    finally:
        await engine.dispose()


def test_draft_preview_publish_and_edit(monkeypatch: pytest.MonkeyPatch) -> None:
    email = f"host-{uuid.uuid4().hex[:10]}@example.com"
    token = f"token-{uuid.uuid4().hex}"
    body = {
        "title": "Excel for a first job",
        "description": "A Saturday morning with spreadsheets.",
        "topics": "Pivot tables\nFormulas that save time",
        "date": "2026-12-20",
        "seats": 40,
        "starts": "10:00",
        "ends": "13:00",
        "mode": "hybrid",
        "venue": "Indiranagar, Bengaluru",
        "map_url": "https://maps.example/place",
        "meet_url": "https://meet.google.com/abc-defg-hij",
        "language": "English",
        "standard_rupees": 249,
        "early_rupees": 199,
        "early_ends": "2026-12-18",
        "why_headline": "Three sheets. One morning.",
        "why_intro": "For anyone who lives in a workbook.",
        "why": "Learn live: Ask questions as we build",
        "help_headline": "Beyond the morning. A workbook you keep.",
        "help": "Interview ready: Explain a pivot you made",
    }
    try:
        with _client(monkeypatch, token, email) as client:
            headers = _csrf(client)
            signed = client.post("/api/v1/auth/session", json={"id_token": token}, headers=headers)
            assert signed.status_code == 200, signed.text
            missing = client.get("/api/v1/hosts/me")
            assert missing.status_code == 404
            host = client.post(
                "/api/v1/hosts",
                json={
                    "name": "Meera Nair",
                    "headline": "Analyst",
                    "email": email,
                    "phone": "9876543210",
                },
                headers=headers,
            )
            assert host.status_code == 200, host.text
            assert "host" in client.get("/api/v1/me").json()["roles"]
            created = client.post("/api/v1/host/workshops", json=body, headers=headers)
            assert created.status_code == 200, created.text
            workshop = created.json()
            assert workshop["status"] == "draft"
            assert workshop["slug"] == "excel-for-a-first-job"
            preview = client.get(f"/api/v1/preview/{workshop['id']}")
            assert preview.status_code == 200, preview.text
            assert preview.json()["preview"]["label"] == "Preview · Draft"
            public = client.get(f"/api/v1/workshops/{workshop['slug']}")
            assert public.status_code == 404
            published = client.post(
                f"/api/v1/host/workshops/{workshop['id']}/publish",
                headers=headers,
            )
            assert published.status_code == 200, published.text
            assert published.json()["status"] == "published"
            live = client.get(f"/api/v1/workshops/{workshop['slug']}")
            assert live.status_code == 200
            assert live.json()["title"] == "Excel for a first job"
            edited = client.patch(
                f"/api/v1/host/workshops/{workshop['id']}",
                json={
                    **body,
                    "title": "Excel for your first job",
                    "version": published.json()["version"],
                },
                headers=headers,
            )
            assert edited.status_code == 200, edited.text
            assert edited.json()["status"] == "published"
            assert edited.json()["slug"] == "excel-for-a-first-job"
            again = client.get("/api/v1/workshops/excel-for-a-first-job")
            assert again.status_code == 200
            assert again.json()["title"] == "Excel for your first job"
            stale = client.patch(
                f"/api/v1/host/workshops/{workshop['id']}",
                json={**body, "version": 1},
                headers=headers,
            )
            assert stale.status_code == 409
    finally:
        import asyncio

        asyncio.run(_remove(email))
