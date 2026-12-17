import hashlib
import hmac
import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_db
from app.http import fail
from app.models import WebhookEvent
from app.jobs.seat_reserved import queue_seat_reserved
from app.payments.confirm import confirm_captured_payment
from app.payments.razorpay import captured_at

logger = logging.getLogger("thankses.checkout")
router = APIRouter()

_MAX_EVENT_ID = 128


def _entity(payload: object, *path: str) -> dict[str, Any] | None:
    current: object = payload
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current if isinstance(current, dict) else None


def _payment_fields(payload: dict[str, Any]) -> tuple[str, str, int, str, dict[str, Any]] | None:
    payment = _entity(payload, "payload", "payment", "entity")
    if payment is None:
        return None
    order_id = payment.get("order_id")
    payment_id = payment.get("id")
    amount = payment.get("amount")
    currency = payment.get("currency")
    if not isinstance(order_id, str) or not order_id:
        return None
    if not isinstance(payment_id, str) or not payment_id:
        return None
    if not isinstance(amount, int):
        return None
    if not isinstance(currency, str) or not currency:
        return None
    return order_id, payment_id, amount, currency, payment


def _stored_payload(event_type: str, payment: dict[str, Any], order_id: str) -> dict[str, object]:
    return {
        "event": event_type,
        "order_id": order_id,
        "payment_id": payment.get("id"),
        "amount": payment.get("amount"),
        "currency": payment.get("currency"),
        "status": payment.get("status"),
        "created_at": payment.get("created_at"),
    }


@router.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    settings = get_settings()
    if not settings.razorpay_webhook_secret:
        fail(503, "not_ready", "Webhook is not configured")
    body = await request.body()
    signature = request.headers.get("x-razorpay-signature", "")
    expected = hmac.new(
        settings.razorpay_webhook_secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()
    if not signature or not hmac.compare_digest(expected.encode(), signature.encode()):
        fail(400, "validation_error", "Invalid webhook signature")
    event_id = request.headers.get("x-razorpay-event-id", "").strip()
    if not event_id or len(event_id) > _MAX_EVENT_ID:
        fail(400, "validation_error", "Invalid webhook signature")
    try:
        parsed: Any = json.loads(body)
    except ValueError:
        fail(400, "validation_error", "Invalid webhook payload")
    if not isinstance(parsed, dict):
        fail(400, "validation_error", "Invalid webhook payload")
    event_type = parsed.get("event")
    if not isinstance(event_type, str) or not event_type:
        event_type = "unknown"

    duplicate = await db.scalar(
        select(WebhookEvent.id).where(
            WebhookEvent.provider == "razorpay",
            WebhookEvent.event_id == event_id,
        )
    )
    if duplicate is not None:
        return {"status": "ok"}

    fields = _payment_fields(parsed) if event_type in {"payment.captured", "order.paid"} else None
    stored = (
        _stored_payload(event_type, fields[4], fields[0])
        if fields is not None
        else {"event": event_type}
    )
    db.add(
        WebhookEvent(
            provider="razorpay",
            event_id=event_id,
            type=event_type,
            payload=stored,
        )
    )
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        return {"status": "ok"}

    if event_type == "payment.failed":
        logger.info("razorpay payment failed")
        await db.commit()
        return {"status": "ok"}
    if event_type not in {"payment.captured", "order.paid"}:
        logger.info("ignored razorpay event type")
        await db.commit()
        return {"status": "ok"}
    if fields is None:
        logger.warning("unusable razorpay payment event")
        await db.commit()
        return {"status": "ok"}

    order_id, payment_id, amount, currency, payment = fields
    try:
        result = await confirm_captured_payment(
            db,
            razorpay_order_id=order_id,
            razorpay_payment_id=payment_id,
            amount_paise=amount,
            currency=currency,
            captured_at=captured_at(payment),
        )
        if result.outcome == "unknown_order":
            logger.warning("unknown razorpay order on webhook")
        await db.commit()
        if result.outcome == "paid" and result.registration_id is not None:
            await queue_seat_reserved(request.app.state.redis, db, result.registration_id)
    except OperationalError:
        await db.rollback()
        logger.warning("temporary webhook failure")
        fail(503, "not_ready", "Webhook could not be processed")
    except IntegrityError:
        await db.rollback()
        logger.warning("webhook collided with an in-flight confirmation")
        fail(503, "not_ready", "Webhook could not be processed")
    return {"status": "ok"}
