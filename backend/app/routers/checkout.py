import hashlib
import hmac
import logging
import secrets
import uuid
from datetime import timedelta

import httpx
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.accounts import now
from app.auth.deps import CurrentUser, require_user
from app.auth.values import normalize_email, normalize_phone
from app.config import get_settings
from app.db import get_db
from app.http import fail
from app.models import (
    HostLedger,
    Order,
    Pass,
    Payment,
    Registration,
    SeatHold,
    TermsAcceptance,
    TestimonialConsent,
    Workshop,
)
from app.catalog.format import early_is_open

logger = logging.getLogger("thankses.checkout")
router = APIRouter()


async def current(request: Request, db: AsyncSession = Depends(get_db)) -> CurrentUser:
    return await require_user(request, db)


class RegistrationIn(BaseModel):
    slug: str
    plan: str = "standard"
    name: str = ""
    email: str = ""
    phone: str = ""
    feature: bool = False


class VerifyIn(BaseModel):
    registration_id: str
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded.strip():
        return forwarded.split(",")[0].strip() or "unknown"
    if request.client is None:
        return "unknown"
    return request.client.host


async def _open_registration(
    db: AsyncSession,
    user_id: uuid.UUID,
    workshop_id: uuid.UUID,
) -> Registration | None:
    return await db.scalar(
        select(Registration).where(
            Registration.user_id == user_id,
            Registration.workshop_id == workshop_id,
            Registration.status.in_(("pending", "paid")),
        )
    )


async def _held(db: AsyncSession, workshop_id: uuid.UUID) -> int:
    moment = now()
    paid = await db.scalar(
        select(func.count())
        .select_from(Registration)
        .where(Registration.workshop_id == workshop_id, Registration.status == "paid")
    )
    holds = await db.scalar(
        select(func.count())
        .select_from(SeatHold)
        .where(
            SeatHold.workshop_id == workshop_id,
            SeatHold.state == "held",
            SeatHold.expires_at > moment,
        )
    )
    return int(paid or 0) + int(holds or 0)


def razorpay_error_message(payload: object) -> str:
    if not isinstance(payload, dict):
        return ""
    err = payload.get("error")
    if not isinstance(err, dict):
        return ""
    description = err.get("description")
    if isinstance(description, str) and description.strip():
        return description.strip()[:200]
    return ""


def _checkout(registration: Registration, order: Order, key_id: str) -> dict[str, object]:
    return {
        "registration_id": str(registration.id),
        "order_id": order.razorpay_order_id,
        "amount": registration.amount_paise,
        "currency": "INR",
        "key_id": key_id,
        "already_registered": registration.status == "paid",
    }


async def _razorpay_order(receipt: str, amount: int, registration_id: uuid.UUID) -> str:
    settings = get_settings()
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        fail(503, "not_ready", "Payment checkout is not configured")
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                "https://api.razorpay.com/v1/orders",
                auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                json={
                    "amount": amount,
                    "currency": "INR",
                    "receipt": receipt,
                    "notes": {"registration_id": str(registration_id)},
                },
            )
    except httpx.HTTPError:
        fail(503, "not_ready", "Payment checkout could not be reached")
    try:
        payload: object = response.json()
    except ValueError:
        payload = None
    if response.status_code in {401, 403}:
        logger.warning("razorpay rejected credentials")
        fail(503, "not_ready", "Payment checkout is not configured")
    if response.status_code >= 400:
        detail = razorpay_error_message(payload)
        logger.warning("razorpay order failed status=%s detail=%s", response.status_code, detail)
        fail(503, "not_ready", detail or "Payment checkout could not be started")
    if not isinstance(payload, dict):
        fail(503, "not_ready", "Payment checkout could not be started")
    order_id = payload.get("id")
    if not isinstance(order_id, str) or not order_id:
        fail(503, "not_ready", "Payment checkout could not be started")
    return order_id


@router.post("/registrations")
async def start_registration(
    body: RegistrationIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    settings = get_settings()
    name = body.name.strip()
    if not name:
        fail(400, "validation_error", "Add your name")
    try:
        email = normalize_email(body.email)
        phone = normalize_phone(body.phone)
    except ValueError:
        fail(400, "validation_error", "Enter a valid email and phone")
    if phone is None:
        fail(400, "validation_error", "Enter a valid phone")
    plan = body.plan if body.plan in {"early", "standard"} else "standard"
    workshop = await db.scalar(
        select(Workshop)
        .where(Workshop.slug == body.slug.strip(), Workshop.status == "published")
        .with_for_update()
    )
    if workshop is None:
        fail(404, "not_found", "This workshop is not live")
    if plan == "early" and not early_is_open(workshop.early_bird_ends_at, now()):
        fail(400, "validation_error", "Early bird has ended")
    amount = workshop.early_paise if plan == "early" else workshop.standard_paise
    existing = await _open_registration(db, user.id, workshop.id)
    if existing is not None and existing.status == "paid":
        order = await db.scalar(select(Order).where(Order.registration_id == existing.id))
        if order is None:
            fail(409, "conflict", "This registration is already confirmed")
        return _checkout(existing, order, settings.razorpay_key_id)
    if existing is not None:
        hold = await db.scalar(select(SeatHold).where(SeatHold.registration_id == existing.id))
        order = await db.scalar(select(Order).where(Order.registration_id == existing.id))
        live = hold is not None and hold.state == "held" and hold.expires_at > now()
        if live and order is not None and order.razorpay_order_id:
            existing.attendee_name = name
            existing.email = email
            existing.phone_e164 = phone
            await db.commit()
            return _checkout(existing, order, settings.razorpay_key_id)
        existing.status = "expired"
        if hold is not None and hold.state == "held":
            hold.state = "expired"
        await db.flush()
    if await _held(db, workshop.id) >= workshop.seats:
        fail(409, "sold_out", "This workshop is full")
    registration = Registration(
        user_id=user.id,
        workshop_id=workshop.id,
        plan=plan,
        amount_paise=amount,
        status="pending",
        attendee_name=name,
        email=email,
        phone_e164=phone,
    )
    db.add(registration)
    await db.flush()
    db.add(
        SeatHold(
            registration_id=registration.id,
            workshop_id=workshop.id,
            expires_at=now() + timedelta(minutes=settings.seat_hold_minutes),
            state="held",
        )
    )
    order = Order(
        purpose="registration",
        registration_id=registration.id,
        amount_paise=amount,
        status="created",
    )
    db.add(order)
    if workshop.terms_version_id is not None:
        db.add(
            TermsAcceptance(
                registration_id=registration.id,
                version_id=workshop.terms_version_id,
                ip=_client_ip(request),
            )
        )
    if plan == "early" and body.feature:
        db.add(
            TestimonialConsent(
                registration_id=registration.id,
                consented_at=now(),
                ip=_client_ip(request),
            )
        )
    await db.flush()
    await db.refresh(order)
    order.razorpay_order_id = await _razorpay_order(order.receipt, amount, registration.id)
    await db.commit()
    return _checkout(registration, order, settings.razorpay_key_id)


@router.post("/payments/verify")
async def verify_payment(
    body: VerifyIn,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, str]:
    settings = get_settings()
    if not settings.razorpay_key_secret:
        fail(503, "not_ready", "Payment checkout is not configured")
    try:
        registration_id = uuid.UUID(body.registration_id)
    except ValueError:
        fail(404, "not_found", "Registration not found")
    registration = await db.get(Registration, registration_id)
    if registration is None or registration.user_id != user.id:
        fail(404, "not_found", "Registration not found")
    order = await db.scalar(select(Order).where(Order.registration_id == registration.id))
    if order is None or order.razorpay_order_id != body.razorpay_order_id:
        fail(400, "validation_error", "That payment could not be verified")
    if registration.status == "paid":
        return {"registration_id": str(registration.id)}
    signed = f"{body.razorpay_order_id}|{body.razorpay_payment_id}".encode()
    expected = hmac.new(settings.razorpay_key_secret.encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, body.razorpay_signature):
        fail(400, "validation_error", "That payment could not be verified")
    workshop = await db.get(Workshop, registration.workshop_id, with_for_update=True)
    if workshop is None:
        fail(404, "not_found", "This workshop is not live")
    taken = await db.scalar(
        select(func.max(Registration.seat_number)).where(Registration.workshop_id == workshop.id)
    )
    registration.status = "paid"
    registration.seat_number = int(taken or 0) + 1
    order.status = "paid"
    hold = await db.scalar(select(SeatHold).where(SeatHold.registration_id == registration.id))
    if hold is not None:
        hold.state = "consumed"
    payment = Payment(
        order_id=order.id,
        razorpay_payment_id=body.razorpay_payment_id,
        status="captured",
        amount_paise=registration.amount_paise,
    )
    db.add(payment)
    await db.flush()
    db.add(
        Pass(registration_id=registration.id, public_token=secrets.token_urlsafe(32))
    )
    db.add(
        HostLedger(
            host_id=workshop.host_id,
            payment_id=payment.id,
            gross_paise=registration.amount_paise,
            host_share_paise=None,
            kind="registration",
        )
    )
    await db.commit()
    return {"registration_id": str(registration.id)}
