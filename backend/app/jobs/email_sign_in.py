import logging
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import get_settings
from app.models import EmailLog

logger = logging.getLogger("thankses.worker")


async def handle(job: dict[str, Any]) -> None:
    to = job.get("to")
    link = job.get("link")
    key = job.get("idempotency_key")
    if not isinstance(to, str) or not isinstance(link, str) or not isinstance(key, str):
        raise ValueError("sign-in email job is incomplete")
    settings = get_settings()
    if not settings.resend_api_key:
        raise RuntimeError("email provider is not configured")
    engine = create_async_engine(settings.database_url)
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            existing = await session.scalar(select(EmailLog).where(EmailLog.idempotency_key == key))
            if existing is not None and existing.status == "sent":
                return
            if existing is None:
                existing = EmailLog(
                    template="sign_in",
                    to_address=to,
                    idempotency_key=key,
                    status="queued",
                )
                session.add(existing)
                await session.flush()
            provider_id = await _deliver(to, link, key)
            existing.status = "sent"
            existing.provider_id = provider_id
            await session.commit()
    finally:
        await engine.dispose()
    logger.info("sign-in email sent")


async def _deliver(to: str, link: str, idempotency_key: str) -> str:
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
                "subject": "Sign in to Thankses",
                "text": (
                    "Use this link to sign in to Thankses. "
                    "If you did not ask for it, you can ignore this email.\n\n"
                    f"{link}\n"
                ),
            },
        )
    if response.status_code >= 400:
        logger.error("sign-in email rejected status %s", response.status_code)
        raise RuntimeError("email provider rejected the message")
    payload = response.json()
    provider_id = payload.get("id") if isinstance(payload, dict) else None
    if not isinstance(provider_id, str):
        raise RuntimeError("email provider returned no id")
    return provider_id
