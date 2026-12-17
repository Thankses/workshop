import asyncio
import uuid

import pytest
from app.config import get_settings
from app.db import session_maker
from app.jobs.seat_reserved import _body, handle
from app.models import EmailLog
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import create_async_engine


def test_seat_reserved_email_mentions_meeting_link_timing() -> None:
    subject, text = _body(
        {
            "name": "Rohan Kulkarni",
            "title": "Master Claude.ai",
            "host": "Jobin Selvanose",
            "when": "Mon, 14 Dec · 10:00 AM IST",
            "where": "Online",
            "seat": "3",
            "confirm_url": "https://thankses.com/registrations/abc",
        }
    )
    assert subject.startswith("Your seat is reserved")
    assert "Rohan Kulkarni" in text
    assert "1 day before" in text
    assert "meeting link" in text.lower()
    assert "meet.google" not in text.lower()
    assert "https://thankses.com/registrations/abc" in text


def test_seat_reserved_job_sends_once(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[str] = []

    async def fake_deliver(_to: str, _subject: str, _text: str, key: str) -> str:
        sent.append(key)
        return "re_test"

    monkeypatch.setattr("app.jobs.seat_reserved._deliver", fake_deliver)
    settings = get_settings()
    previous = settings.resend_api_key
    settings.resend_api_key = previous or "test-not-sent"
    key = f"seat-reserved:{uuid.uuid4()}"
    job = {
        "kind": "email.seat_reserved",
        "idempotency_key": key,
        "to": f"t-{uuid.uuid4().hex[:8]}@example.com",
        "name": "Rohan",
        "title": "A workshop",
        "host": "Host",
        "when": "Mon, 14 Dec · 10:00 AM IST",
        "where": "Online",
        "seat": "1",
        "confirm_url": "https://thankses.com/registrations/x",
    }
    try:
        asyncio.run(handle(job))
        asyncio.run(handle(job))
        assert sent == [key]
    finally:
        settings.resend_api_key = previous

        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await session.execute(delete(EmailLog).where(EmailLog.idempotency_key == key))
                await session.commit()
            await engine.dispose()

        asyncio.run(wipe())
