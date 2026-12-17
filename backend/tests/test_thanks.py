import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from app.config import get_settings
from app.db import session_maker
from app.main import create_app
from app.models import Host, Thanks, User, UserRole, Workshop
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import create_async_engine

START = datetime(2027, 6, 14, 4, 30, tzinfo=UTC)


def _csrf(client: TestClient) -> dict[str, str]:
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return {"X-CSRF-Token": response.json()["csrf_token"]}


@pytest.fixture
def client() -> TestClient:
    get_settings.cache_clear()
    with TestClient(create_app()) as test_client:
        yield test_client
    get_settings.cache_clear()


async def _insert_host() -> tuple[str, uuid.UUID]:
    engine = create_async_engine(get_settings().database_url)
    async with session_maker(engine)() as session:
        user = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"host-{uuid.uuid4().hex[:10]}@example.com",
            name="Host",
        )
        session.add(user)
        await session.flush()
        session.add(UserRole(user_id=user.id, role="host"))
        host = Host(
            user_id=user.id,
            name="Host",
            headline="Host",
            email=f"host-{uuid.uuid4().hex[:10]}@example.com",
            phone_e164="+919000000001",
            slug=f"h-{uuid.uuid4().hex[:12]}",
            added_by="admin",
        )
        session.add(host)
        await session.flush()
        session.add(
            Workshop(
                host_id=host.id,
                slug=f"ws-{uuid.uuid4().hex[:12]}",
                status="published",
                created_by="admin",
                title="Thanks tests",
                starts_at=START,
                ends_at=START + timedelta(hours=3),
                seats=10,
                mode="online",
                language="English",
                standard_paise=24900,
                early_paise=19900,
                early_bird_ends_at=START,
            )
        )
        await session.commit()
        result = host.slug, host.id
    await engine.dispose()
    return result


async def _wipe(host_id: uuid.UUID) -> None:
    engine = create_async_engine(get_settings().database_url)
    async with session_maker(engine)() as session:
        host = await session.get(Host, host_id)
        user_id = host.user_id if host is not None else None
        await session.execute(delete(Thanks).where(Thanks.host_id == host_id))
        await session.execute(delete(Workshop).where(Workshop.host_id == host_id))
        await session.execute(delete(Host).where(Host.id == host_id))
        if user_id is not None:
            await session.execute(delete(UserRole).where(UserRole.user_id == user_id))
            await session.execute(delete(User).where(User.id == user_id))
        await session.commit()
    await engine.dispose()


def test_guest_can_send_free_thanks(client: TestClient) -> None:
    slug, host_id = asyncio.run(_insert_host())
    try:
        response = client.post(
            f"/api/v1/hosts/{slug}/thanks",
            json={"rating": 4, "message": "Great session", "chips": ["Helpful starter kit", "Nope"]},
            headers=_csrf(client),
        )
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "confirmed"

        page = client.get(f"/api/v1/hosts/{slug}")
        assert page.status_code == 200
        assert page.json()["host"]["thanks_label"] == "1 Thankses"

        async def stored() -> tuple[int, list[str], str, str | None]:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                row = await session.scalar(
                    select(Thanks).where(Thanks.id == uuid.UUID(response.json()["id"]))
                )
                assert row is not None
                result = row.rating, list(row.chips), row.kind, row.guest_ip_hash
            await engine.dispose()
            return result

        rating, chips, kind, ip_hash = asyncio.run(stored())
        assert rating == 4
        assert chips == ["Helpful starter kit"]
        assert kind == "free"
        assert ip_hash
    finally:
        asyncio.run(_wipe(host_id))


def test_thanks_requires_rating(client: TestClient) -> None:
    slug, host_id = asyncio.run(_insert_host())
    try:
        response = client.post(
            f"/api/v1/hosts/{slug}/thanks",
            json={"message": "Nice"},
            headers=_csrf(client),
        )
        assert response.status_code == 422
    finally:
        asyncio.run(_wipe(host_id))


def test_thanks_gift_is_not_charged(client: TestClient) -> None:
    slug, host_id = asyncio.run(_insert_host())
    try:
        response = client.post(
            f"/api/v1/hosts/{slug}/thanks",
            json={"rating": 5, "gift": "coffee", "amount_paise": 19900},
            headers=_csrf(client),
        )
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "not_ready"

        async def count() -> int:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                rows = await session.scalars(select(Thanks.id).where(Thanks.host_id == host_id))
                total = len(list(rows))
            await engine.dispose()
            return total

        assert asyncio.run(count()) == 0
    finally:
        asyncio.run(_wipe(host_id))
