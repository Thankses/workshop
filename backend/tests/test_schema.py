import uuid
from datetime import UTC, datetime, timedelta

import pytest
from app.config import get_settings
from app.models import Host, Registration, User, Workshop
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

EXPECTED_TABLES = {
    "users",
    "user_roles",
    "sessions",
    "hosts",
    "workshops",
    "slug_redirects",
    "workshop_content",
    "workshop_points",
    "workshop_sessions",
    "session_bullets",
    "cover_items",
    "faq_items",
    "content_revisions",
    "host_revisions",
    "registrations",
    "seat_holds",
    "orders",
    "payments",
    "refunds",
    "subscriptions",
    "passes",
    "checkins",
    "attendance",
    "host_ledger",
    "thanks",
    "feedback",
    "certificates",
    "testimonial_consents",
    "terms_versions",
    "terms_clauses",
    "terms_acceptances",
    "notifications",
    "webhook_events",
    "email_logs",
    "email_templates",
    "site_settings",
    "media_assets",
    "media_usages",
    "audit_logs",
    "pages_content_versions",
}


@pytest.fixture
async def engine():
    get_settings.cache_clear()
    db = create_async_engine(get_settings().database_url, pool_pre_ping=True)
    try:
        yield db
    finally:
        await db.dispose()
        get_settings.cache_clear()


async def test_migration_created_the_schema(engine) -> None:
    async with engine.connect() as connection:
        names = await connection.run_sync(
            lambda sync: set(inspect(sync).get_table_names())
        )
        missing = EXPECTED_TABLES - names
        assert not missing
        sequences = await connection.execute(
            text(
                "SELECT sequencename FROM pg_sequences "
                "WHERE sequencename IN "
                "('pass_code_seq', 'certificate_code_seq', 'receipt_code_seq')"
            )
        )
        assert {row[0] for row in sequences} == {
            "pass_code_seq",
            "certificate_code_seq",
            "receipt_code_seq",
        }


async def test_open_registration_is_unique_per_user_and_workshop(engine) -> None:
    start = datetime(2026, 12, 14, 4, 30, tzinfo=UTC)
    async with engine.connect() as connection:
        await connection.begin()
        try:
            user_id = uuid.uuid4()
            host_id = uuid.uuid4()
            workshop_id = uuid.uuid4()
            await connection.execute(
                User.__table__.insert(),
                {
                    "id": user_id,
                    "firebase_uid": f"uid-{user_id}",
                    "email": f"{user_id}@example.com",
                    "name": "Rohan Kulkarni",
                },
            )
            await connection.execute(
                Host.__table__.insert(),
                {
                    "id": host_id,
                    "name": "Jobin Selvanose",
                    "headline": "AI Expert Engineer",
                    "email": f"{host_id}@example.com",
                    "phone_e164": "+919000000001",
                    "slug": f"host-{host_id.hex[:12]}",
                    "added_by": "admin",
                },
            )
            await connection.execute(
                Workshop.__table__.insert(),
                {
                    "id": workshop_id,
                    "host_id": host_id,
                    "slug": f"ws-{workshop_id.hex[:12]}",
                    "created_by": "admin",
                    "title": "Master Claude.ai, Claude Code & Claude Ship",
                    "starts_at": start,
                    "ends_at": start + timedelta(hours=3),
                    "seats": 100,
                    "mode": "hybrid",
                    "language": "Malayalam + English",
                    "standard_paise": 24900,
                    "early_paise": 19900,
                    "early_bird_ends_at": datetime(2026, 12, 10, 18, 29, 59, tzinfo=UTC),
                },
            )
            row = {
                "user_id": user_id,
                "workshop_id": workshop_id,
                "plan": "early",
                "amount_paise": 19900,
                "status": "pending",
                "attendee_name": "Rohan Kulkarni",
                "email": "rohan@example.com",
                "phone_e164": "+919876543210",
            }
            await connection.execute(Registration.__table__.insert(), row)
            with pytest.raises(IntegrityError):
                await connection.execute(Registration.__table__.insert(), row)
        finally:
            await connection.rollback()


async def test_failed_registration_frees_the_slot(engine) -> None:
    start = datetime(2026, 12, 14, 4, 30, tzinfo=UTC)
    async with engine.connect() as connection:
        await connection.begin()
        try:
            user_id = uuid.uuid4()
            host_id = uuid.uuid4()
            workshop_id = uuid.uuid4()
            await connection.execute(
                User.__table__.insert(),
                {
                    "id": user_id,
                    "firebase_uid": f"uid-{user_id}",
                    "email": f"{user_id}@example.com",
                    "name": "Rohan Kulkarni",
                },
            )
            await connection.execute(
                Host.__table__.insert(),
                {
                    "id": host_id,
                    "name": "Jobin Selvanose",
                    "headline": "AI Expert Engineer",
                    "email": f"{host_id}@example.com",
                    "phone_e164": "+919000000001",
                    "slug": f"host-{host_id.hex[:12]}",
                    "added_by": "self",
                },
            )
            await connection.execute(
                Workshop.__table__.insert(),
                {
                    "id": workshop_id,
                    "host_id": host_id,
                    "slug": f"ws-{workshop_id.hex[:12]}",
                    "created_by": "host",
                    "title": "A workshop",
                    "starts_at": start,
                    "ends_at": start + timedelta(hours=2),
                    "seats": 10,
                    "mode": "online",
                    "language": "English",
                    "standard_paise": 24900,
                    "early_paise": 19900,
                    "early_bird_ends_at": start,
                },
            )
            first = {
                "id": uuid.uuid4(),
                "user_id": user_id,
                "workshop_id": workshop_id,
                "plan": "standard",
                "amount_paise": 24900,
                "status": "failed",
                "attendee_name": "Rohan Kulkarni",
                "email": "rohan@example.com",
                "phone_e164": "+919876543210",
            }
            second = dict(first)
            second["id"] = uuid.uuid4()
            second["status"] = "pending"
            await connection.execute(Registration.__table__.insert(), first)
            await connection.execute(Registration.__table__.insert(), second)
            count = await connection.scalar(
                text("SELECT count(*) FROM registrations WHERE workshop_id = :id"),
                {"id": workshop_id},
            )
            assert count == 2
        finally:
            await connection.rollback()
