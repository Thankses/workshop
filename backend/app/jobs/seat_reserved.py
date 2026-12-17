import logging
from typing import Any
from uuid import UUID

import httpx
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.catalog.format import clock_label, weekday_label
from app.config import get_settings
from app.models import EmailLog, Host, Registration, Workshop
from app.queue import enqueue

logger = logging.getLogger("thankses.worker")


async def queue_seat_reserved(redis: Redis, session: AsyncSession, registration_id: UUID) -> None:
    settings = get_settings()
    if not settings.resend_api_key:
        logger.info("seat reserved email skipped")
        return
    registration = await session.get(Registration, registration_id)
    if registration is None or registration.status != "paid":
        return
    workshop = await session.get(Workshop, registration.workshop_id)
    if workshop is None:
        return
    host = await session.get(Host, workshop.host_id)
    day = weekday_label(workshop.starts_at, workshop.timezone)
    when = f"{day} · {clock_label(workshop.starts_at, workshop.timezone, minutes=True)} IST"
    if workshop.mode == "online":
        where = "Online"
    elif workshop.mode == "hybrid":
        where = f"{workshop.venue} & Online" if workshop.venue else "Online"
    else:
        where = workshop.venue or "Venue to be shared"
    job = {
        "kind": "email.seat_reserved",
        "idempotency_key": f"seat-reserved:{registration.id}",
        "to": registration.email,
        "name": registration.attendee_name,
        "title": workshop.title,
        "host": host.name if host is not None else "your host",
        "when": when,
        "where": where,
        "seat": str(registration.seat_number or ""),
        "confirm_url": f"{settings.public_app_url.rstrip('/')}/registrations/{registration.id}",
    }
    try:
        await enqueue(redis, job)
    except RedisError:
        logger.warning("seat reserved email was not queued")


def _body(job: dict[str, Any]) -> tuple[str, str]:
    name = str(job.get("name") or "there")
    title = str(job.get("title") or "the workshop")
    host = str(job.get("host") or "your host")
    when = str(job.get("when") or "")
    where = str(job.get("where") or "")
    seat = str(job.get("seat") or "")
    confirm_url = str(job.get("confirm_url") or "")
    subject = f"Your seat is reserved · {title}"
    lines = [
        f"Hi {name},",
        "",
        f"Your seat for {title} with {host} is reserved.",
        "",
        f"When: {when}" if when else "",
        f"Where: {where}" if where else "",
        f"Seat: {seat}" if seat else "",
        "",
        "We'll email your meeting link 1 day before the session. You don't need it yet.",
        "",
        "View your confirmation:",
        confirm_url,
        "",
        "Thankses",
    ]
    text = "\n".join(line for line in lines if line is not None)
    return subject, text


async def handle(job: dict[str, Any]) -> None:
    to = job.get("to")
    key = job.get("idempotency_key")
    if not isinstance(to, str) or not isinstance(key, str):
        raise ValueError("seat reserved email job is incomplete")
    settings = get_settings()
    if not settings.resend_api_key:
        raise RuntimeError("email provider is not configured")
    subject, text = _body(job)
    engine = create_async_engine(settings.database_url)
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            existing = await session.scalar(select(EmailLog).where(EmailLog.idempotency_key == key))
            if existing is not None and existing.status == "sent":
                return
            if existing is None:
                existing = EmailLog(
                    template="seat_reserved",
                    to_address=to,
                    idempotency_key=key,
                    status="queued",
                )
                session.add(existing)
                await session.flush()
            provider_id = await _deliver(to, subject, text, key)
            existing.status = "sent"
            existing.provider_id = provider_id
            await session.commit()
    finally:
        await engine.dispose()
    logger.info("seat reserved email sent")


async def _deliver(to: str, subject: str, text: str, idempotency_key: str) -> str:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {settings.resend_api_key}",
                "Idempotency-Key": idempotency_key,
            },
            json={
                "from": settings.email_from,
                "to": [to],
                "subject": subject,
                "text": text,
            },
        )
    if response.status_code >= 400:
        logger.error("seat reserved email rejected status %s", response.status_code)
        raise RuntimeError("email provider rejected the message")
    payload = response.json()
    provider_id = payload.get("id") if isinstance(payload, dict) else None
    if not isinstance(provider_id, str):
        raise RuntimeError("email provider returned no id")
    return provider_id
